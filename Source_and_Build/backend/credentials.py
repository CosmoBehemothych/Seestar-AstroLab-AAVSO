"""Local user-scoped credentials; use Windows DPAPI, never the JS mirror.

Non-Windows source development and unavailable DPAPI deliberately fall back to
process memory only. There is no plaintext file fallback. Empty updates never
erase a secret: deletion requires a separate explicit operation.
"""
from __future__ import annotations

import base64
import ctypes
import json
import os
import tempfile
import threading

KINDS = {"target_tool", "aid"}


class CredentialStore:
    def __init__(self, path: str):
        self.path=path
        self._lock=threading.RLock()
        # Only unpersisted credentials are retained here. The protected store is
        # authoritative after a restart.
        self._memory={}

    @staticmethod
    def _secure_available():
        return os.name=="nt"

    @staticmethod
    def _dpapi(data: bytes, decrypt: bool=False) -> bytes:
        from ctypes import wintypes
        class BLOB(ctypes.Structure):
            _fields_=[("cbData",wintypes.DWORD),("pbData",ctypes.POINTER(ctypes.c_ubyte))]
        if os.name!="nt":
            raise OSError("Windows DPAPI is unavailable")
        src=(ctypes.c_ubyte*len(data)).from_buffer_copy(data)
        incoming=BLOB(len(data),src); outgoing=BLOB()
        crypt=ctypes.WinDLL("crypt32",use_last_error=True)
        kernel=ctypes.WinDLL("kernel32",use_last_error=True)
        fn=crypt.CryptUnprotectData if decrypt else crypt.CryptProtectData
        fn.restype=wintypes.BOOL
        fn.argtypes=[ctypes.POINTER(BLOB),ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,wintypes.DWORD,ctypes.POINTER(BLOB)]
        kernel.LocalFree.argtypes=[ctypes.c_void_p]
        kernel.LocalFree.restype=ctypes.c_void_p
        # CRYPTPROTECT_UI_FORBIDDEN; current Windows user, not machine scope
        if not fn(ctypes.byref(incoming),None,None,None,None,1,ctypes.byref(outgoing)):
            raise OSError("Windows credential protection failed")
        try:
            return ctypes.string_at(outgoing.pbData,outgoing.cbData)
        finally:
            # DPAPI owns output; never keep it in the document/webview mirror.
            kernel.LocalFree(ctypes.cast(outgoing.pbData,ctypes.c_void_p))

    def _load(self):
        if not os.path.exists(self.path): return {}
        with open(self.path,encoding="utf-8") as f:
            data=json.load(f)
        if not isinstance(data,dict): raise ValueError("Invalid protected credential store")
        return data

    def _decode(self, value):
        if value is None:
            return ""
        if not isinstance(value,str):
            raise ValueError("Invalid protected credential")
        return self._dpapi(base64.b64decode(value,validate=True),True).decode("utf-8")

    def _write(self,data):
        parent=os.path.dirname(os.path.abspath(self.path)); os.makedirs(parent,exist_ok=True)
        tmp=None
        try:
            fd,tmp=tempfile.mkstemp(prefix=".credentials-",dir=parent)
            with os.fdopen(fd,"w",encoding="utf-8") as f:
                json.dump(data,f);f.flush();os.fsync(f.fileno())
            os.replace(tmp,self.path);tmp=None
        finally:
            if tmp and os.path.exists(tmp): os.unlink(tmp)

    @staticmethod
    def _valid(kind,value):
        return isinstance(kind,str) and kind in KINDS and isinstance(value,str) and len(value)<=4096 and not any(ord(x)<32 for x in value)

    def _state(self,kind):
        if kind in self._memory:
            return "session",self._memory[kind]
        if not self._secure_available():
            return "unavailable",""
        try:
            value=self._decode(self._load().get(kind))
            return ("saved" if value else "missing"),value
        except (OSError,ValueError,TypeError):
            return "error",""

    def get(self, kind):
        if not isinstance(kind,str) or kind not in KINDS: return ""
        with self._lock:
            return self._state(kind)[1]

    def _result(self,kind,ok=True,**details):
        state,value=self._state(kind)
        return {"ok":ok,"persisted":state=="saved","configured":bool(value),
                "state":state,**details}

    def set(self,kind,value):
        if not self._valid(kind,value):
            return {"ok":False,"errorCode":"INVALID_CREDENTIAL"}
        with self._lock:
            val=value.strip()
            if not val:
                # A blank Save is a no-op, even when called outside the UI.
                return self._result(kind)
            if not self._secure_available():
                self._memory[kind]=val
                return self._result(kind)
            try:
                data=self._load()
                encoded=base64.b64encode(self._dpapi(val.encode("utf-8"))).decode("ascii")
                # Verify DPAPI round-trip before replacing the previous secret.
                if self._decode(encoded)!=val:
                    raise ValueError("Credential protection verification failed")
                data[kind]=encoded
                self._write(data)
                if self._decode(self._load().get(kind))!=val:
                    raise ValueError("Credential persistence verification failed")
                self._memory.pop(kind,None)
                return self._result(kind)
            except (OSError,ValueError,TypeError):
                self._memory[kind]=val
                return self._result(kind,warningCode="SESSION_ONLY")

    def clear(self,kind):
        if not isinstance(kind,str) or kind not in KINDS:
            return {"ok":False,"errorCode":"INVALID_CREDENTIAL"}
        with self._lock:
            if self._secure_available():
                try:
                    data=self._load()
                    # A tombstone prevents automatic migration from resurrecting an
                    # explicitly removed credential if an old browser origin survives.
                    data[kind]=None
                    self._write(data)
                    if kind not in self._load() or self._load()[kind] is not None:
                        raise ValueError("Credential removal verification failed")
                except (OSError,ValueError,TypeError):
                    return self._result(kind,False,errorCode="CLEAR_FAILED")
            self._memory.pop(kind,None)
            return self._result(kind,cleared=True)

    def migrate(self,kind,value):
        """One-way migrate only accessible legacy plaintext.

        Do not overwrite another valid protected credential, resurrect a cleared
        one, or ask callers to remove legacy plaintext before verification.
        """
        if not self._valid(kind,value) or not value.strip():
            return {"ok":False,"errorCode":"INVALID_CREDENTIAL"}
        with self._lock:
            if not self._secure_available():
                return self._result(kind,False,legacySafeToDelete=False,errorCode="PROTECTION_UNAVAILABLE")
            try:
                data=self._load()
                if kind in data:
                    if data[kind] is None:  # explicit removal, not a missing value
                        return self._result(kind,legacySafeToDelete=True)
                    existing=self._decode(data[kind])
                    return self._result(kind,legacySafeToDelete=existing==value.strip())
            except (OSError,ValueError,TypeError):
                return self._result(kind,False,legacySafeToDelete=False,errorCode="PROTECTION_UNAVAILABLE")
            if kind in self._memory and self._memory[kind]!=value.strip():
                return self._result(kind,legacySafeToDelete=False)
            result=self.set(kind,value)
            result["legacySafeToDelete"]=bool(result.get("persisted"))
            return result

    def status(self):
        with self._lock:
            states={kind:self._state(kind)[0] for kind in KINDS}
            return {"ok":True,"target_tool":states["target_tool"] in ("saved","session"),
                    "aid":states["aid"] in ("saved","session"),
                    "states":states,"persistentAvailable":self._secure_available()}
