# Audit 58 skip — baseline dd42f37

Run 48596997940; jobs L3.12 149332292447, L3.13 149332292205, W3.12 149332292408, W3.13 149332291677. 16+16+13+13=58. 16 identitas unik.

| Test | L3.12 | L3.13 | W3.12 | W3.13 | Alasan | Profil / disposisi |
|---|---|---|---|---|---|---|
| test_v6_mission01.EngineTests.test_control_and_round_trip | SKIP | SKIP | SKIP | SKIP | isolated NautilusTrader candidate not installed | V1 terisolasi, AQ_REQUIRE_V6_ENGINE=1; NOT_RUN C07 |
| test_v6_mission01.EngineTests.test_late_signal_is_not_filled | SKIP | SKIP | SKIP | SKIP | isolated NautilusTrader candidate not installed | V1 terisolasi, AQ_REQUIRE_V6_ENGINE=1; NOT_RUN C07 |
| test_v6_mission01.EngineTests.test_risk_denies_entry_without_fill | SKIP | SKIP | SKIP | SKIP | isolated NautilusTrader candidate not installed | V1 terisolasi, AQ_REQUIRE_V6_ENGINE=1; NOT_RUN C07 |
| test_v6_mission01.EngineTests.test_stop_gaps_fill_on_later_bid_and_remain_halted | SKIP | SKIP | SKIP | SKIP | isolated NautilusTrader candidate not installed | V1 terisolasi, AQ_REQUIRE_V6_ENGINE=1; NOT_RUN C07 |
| test_v6_mission01.EngineTests.test_widened_spread_denies_entry | SKIP | SKIP | SKIP | SKIP | isolated NautilusTrader candidate not installed | V1 terisolasi, AQ_REQUIRE_V6_ENGINE=1; NOT_RUN C07 |
| test_v6_research.ResearchReplayTests.test_reopen_deduplicate_and_keep_risk_denial | SKIP | SKIP | SKIP | SKIP | optional engine unavailable | V1 terisolasi, AQ_REQUIRE_V6_ENGINE=1; NOT_RUN C07 |
| test_v6_mission03.Rc10Tests.test_quote_observer_error_fails_closed | SKIP | SKIP | SKIP | SKIP | isolated RC10 environment required | RC10 sintetis terisolasi; NOT_RUN C07; no admission |
| test_v6_mission03.Rc10Tests.test_recover_after_durable_fill_and_detect_mismatch | SKIP | SKIP | SKIP | SKIP | isolated RC10 environment required | RC10 sintetis terisolasi; NOT_RUN C07; no admission |
| test_v6_mission03.Rc10Tests.test_s2_risk_denial | SKIP | SKIP | SKIP | SKIP | isolated RC10 environment required | RC10 sintetis terisolasi; NOT_RUN C07; no admission |
| test_v6_mission04.HistoricalTests.test_split_sensitivity_and_replay | SKIP | SKIP | SKIP | SKIP | isolated RC10 environment required | RC10 sintetis terisolasi; NOT_RUN C07; no admission |
| test_v6_mission07.PrecisionTests.test_six_decimal_fill_and_native_accounting | SKIP | SKIP | SKIP | SKIP | isolated RC10 environment required | RC10 sintetis terisolasi; NOT_RUN C07; no admission |
| test_v6_mission18.TerminalCoreTests.test_artifact_accepts_windows_case_and_temp_spelling | SKIP | SKIP | PASS | PASS | Windows path spelling requires Windows | Windows khusus; PASS kedua profil Windows |
| test_v6_mission22b.Mission22BTests.test_provider_settings_edge_ui | SKIP | SKIP | PASS | PASS | Microsoft Edge provider settings scenario requires Windows | Windows khusus; PASS kedua profil Windows |
| test_v6_mission22b.Mission22BTests.test_stage_b_smoke_launcher_offline | SKIP | SKIP | PASS | PASS | Windows PowerShell launcher test requires Windows | Windows khusus; PASS kedua profil Windows |
| test_v6_mission22.EvidenceTests.test_future_forecast_resolution_is_rejected_even_if_resealed | SKIP | SKIP | SKIP | SKIP | locally verified Chronos evidence artifact unavailable | AQ_M22_CHRONOS; gap negative coverage |
| test_v6_mission24.EconomicEventsTests.test_official_revision_matches_and_restarts | SKIP | SKIP | SKIP | SKIP | official workbook capture unavailable | AQ_M24_BLS; protected capture |

24 V1, 20 RC10, 6 platform, 4 Chronos, 4 workbook. Tidak ada dependency wajib Foundation browser yang hilang; isolated gates tetap terbuka. Tidak menyalakan native/historical admission untuk menghilangkan skip.
