import json

with open('ui_audit_full_evidence.json', 'r', encoding='utf-8') as f:
    full_ev = json.load(f)

with open('reliable_ui_audit_evidence.json', 'r', encoding='utf-8') as f:
    rel_ev = json.load(f)

with open('library_test_evidence.json', 'r', encoding='utf-8') as f:
    lib_ev = json.load(f)

with open('duckdb_cross_verification.json', 'r', encoding='utf-8') as f:
    db_ev = json.load(f)

unified = {
    'gate_g09_popup': full_ev.get('popup_audit_g09'),
    'gate_g10_library': lib_ev,
    'gate_g11_channels': {
        'display': rel_ev.get('channels_display'),
        'validation_video_link': rel_ev.get('validation_video_link'),
        'validation_duplicate_handle': rel_ev.get('validation_duplicate_handle'),
    },
    'gate_g12_g15_settings': {
        'save_confirmation': rel_ev.get('settings_save_confirm'),
        'reloaded_settings_ui': rel_ev.get('reloaded_settings_ui'),
    },
    'gate_g16_diagnostics': {
        'metrics': rel_ev.get('diagnostics_metrics'),
        'export_confirmation': rel_ev.get('diagnostics_export_confirm'),
    },
    'duckdb_cross_verification': db_ev,
}

with open('ui_audit_complete_evidence.json', 'w', encoding='utf-8') as f:
    json.dump(unified, f, indent=2)

print("Unified evidence written to ui_audit_complete_evidence.json")
