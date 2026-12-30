"""QA helper: navigate the actual settings category through its real tab button.
Used only when a redesigned route is present. It does NOT force hidden controls,
write DOM state, or bypass a disabled input. Classic tests are unchanged.
"""
def show_settings_control(page, control_id):
    if not page.locator('#uxsSettingsTabs').count():
        return
    target = page.locator('#'+control_id)
    if target.count() != 1:
        return
    category = target.evaluate("e=>e.closest('[data-settings-category]')?.dataset.settingsCategory||null")
    if not category:
        return
    tab=page.locator('#uxsSettingsTab-'+category)
    if tab.get_attribute('aria-selected') != 'true':
        tab.click()
    assert tab.get_attribute('aria-selected') == 'true'
    assert page.locator('#uxsSettingsPanel-'+category).is_visible()
