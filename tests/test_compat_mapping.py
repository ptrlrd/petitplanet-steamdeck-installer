from petit_planet_deck import compat_mapping


def test_assigns_into_existing_sections_regardless_of_case():
    config = {"InstallConfigStore": {"Software": {"valve": {"Steam": {"Other": "1"}}}}}

    compat_mapping.assign_compat_tool(config, 123, "proton_experimental")

    steam = config["InstallConfigStore"]["Software"]["valve"]["Steam"]
    assert steam["Other"] == "1"
    assert steam["CompatToolMapping"]["123"]["name"] == "proton_experimental"
    assert "Valve" not in config["InstallConfigStore"]["Software"]


def test_creates_missing_sections():
    config = {}

    compat_mapping.assign_compat_tool(config, 123, "proton_9")

    assert compat_mapping.assigned_compat_tool(config, 123) == "proton_9"


def test_reports_no_tool_for_unknown_apps():
    assert compat_mapping.assigned_compat_tool({}, 999) == ""
