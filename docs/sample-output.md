# Sample Output

Real output captured from this project with **no credentials configured**
(no `.env` file). Because no credentials exist, every platform is reported as
`failed`, and no request is sent to any platform. This is the expected,
honest behaviour. Timestamps are UTC.

Screenshots of a run with your own credentials can be added to this folder.

## Test run (`pytest -v`)
```text
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-8.4.2, pluggy-1.7.0 -- C:\Users\Asus\AppData\Local\Programs\Python\Python312\python.exe
cachedir: .pytest_cache
rootdir: D:\automated-multi-platform-posting
configfile: pytest.ini
testpaths: tests
plugins: anyio-4.16.0
collecting ... collected 190 items

tests/test_api.py::test_health PASSED                                    [  0%]
tests/test_api.py::test_swagger_docs_and_openapi_are_available PASSED    [  1%]
tests/test_api.py::test_valid_request_returns_all_platform_results PASSED [  1%]
tests/test_api.py::test_response_schema_is_identical_for_success_and_failure PASSED [  2%]
tests/test_api.py::test_partial_failure_is_http_200_with_success_true PASSED [  2%]
tests/test_api.py::test_all_platforms_failing_is_http_200_with_success_false PASSED [  3%]
tests/test_api.py::test_input_is_trimmed_before_posting PASSED           [  3%]
tests/test_api.py::test_invalid_input_returns_422_and_never_reaches_platforms[payload0-message] PASSED [  4%]
tests/test_api.py::test_invalid_input_returns_422_and_never_reaches_platforms[payload1-message] PASSED [  4%]
tests/test_api.py::test_invalid_input_returns_422_and_never_reaches_platforms[payload2-message] PASSED [  5%]
tests/test_api.py::test_invalid_input_returns_422_and_never_reaches_platforms[payload3-message] PASSED [  5%]
tests/test_api.py::test_invalid_input_returns_422_and_never_reaches_platforms[payload4-message] PASSED [  6%]
tests/test_api.py::test_invalid_input_returns_422_and_never_reaches_platforms[payload5-message] PASSED [  6%]
tests/test_api.py::test_invalid_input_returns_422_and_never_reaches_platforms[payload6-message] PASSED [  7%]
tests/test_api.py::test_invalid_input_returns_422_and_never_reaches_platforms[payload7-message] PASSED [  7%]
tests/test_api.py::test_invalid_input_returns_422_and_never_reaches_platforms[payload8-platform] PASSED [  8%]
tests/test_api.py::test_invalid_input_returns_422_and_never_reaches_platforms[payload9-platforms] PASSED [  8%]
tests/test_api.py::test_invalid_json_body_returns_422_with_clean_field PASSED [  9%]
tests/test_api.py::test_get_on_posting_is_405 PASSED                     [ 10%]
tests/test_api.py::test_unexpected_error_returns_clean_500_without_details PASSED [ 10%]
tests/test_api.py::test_debug_setting_never_enables_starlette_debug_mode PASSED [ 11%]
tests/test_config.py::test_default_timeouts_when_env_unset PASSED        [ 11%]
tests/test_config.py::test_valid_timeout_values_are_loaded_and_trimmed PASSED [ 12%]
tests/test_config.py::test_whitespace_timeout_is_treated_as_unset PASSED [ 12%]
tests/test_config.py::test_invalid_timeout_value_raises_clear_error[not-a-number] PASSED [ 13%]
tests/test_config.py::test_invalid_timeout_value_raises_clear_error[10s] PASSED [ 13%]
tests/test_config.py::test_invalid_timeout_value_raises_clear_error[inf] PASSED [ 14%]
tests/test_config.py::test_invalid_timeout_value_raises_clear_error[nan] PASSED [ 14%]
tests/test_config.py::test_negative_timeout_is_rejected PASSED           [ 15%]
tests/test_config.py::test_zero_timeout_is_rejected PASSED               [ 15%]
tests/test_config.py::test_configuration_error_message_never_leaks_credentials PASSED [ 16%]
tests/test_config.py::test_platform_credentials_are_optional PASSED      [ 16%]
tests/test_config.py::test_from_env_loads_all_credential_variables PASSED [ 17%]
tests/test_integration.py::test_five_real_platforms_are_registered PASSED [ 17%]
tests/test_integration.py::test_all_five_platforms_succeed PASSED        [ 18%]
tests/test_integration.py::test_mixed_failures_are_isolated_per_platform PASSED [ 18%]
tests/test_integration.py::test_all_five_platforms_fail PASSED           [ 19%]
tests/test_integration.py::test_no_credentials_means_no_http_calls_and_no_fake_success PASSED [ 20%]
tests/test_integration.py::test_2xx_without_confirmation_is_not_reported_as_success PASSED [ 20%]
tests/test_integration.py::test_credentials_never_appear_in_responses_or_logs PASSED [ 21%]
tests/test_platforms.py::test_devto_success PASSED                       [ 21%]
tests/test_platforms.py::test_devto_unpublished_article_is_not_public PASSED [ 22%]
tests/test_platforms.py::test_devto_response_without_url_is_a_failure PASSED [ 22%]
tests/test_platforms.py::test_mastodon_success_and_url_normalisation PASSED [ 23%]
tests/test_platforms.py::test_mastodon_non_public_visibility_is_reported PASSED [ 23%]
tests/test_platforms.py::test_mastodon_validation_error_detail_is_returned PASSED [ 24%]
tests/test_platforms.py::test_mastodon_response_without_url_is_a_failure PASSED [ 24%]
tests/test_platforms.py::test_bluesky_success_with_link_facet PASSED     [ 25%]
tests/test_platforms.py::test_bluesky_authentication_error_stops_before_posting PASSED [ 25%]
tests/test_platforms.py::test_bluesky_incomplete_session_response_is_a_failure PASSED [ 26%]
tests/test_platforms.py::test_bluesky_missing_post_uri_is_a_failure PASSED [ 26%]
tests/test_platforms.py::test_telegram_success_public_channel PASSED     [ 27%]
tests/test_platforms.py::test_telegram_private_chat_has_no_public_url PASSED [ 27%]
tests/test_platforms.py::test_telegram_unconfirmed_responses_are_failures[body0] PASSED [ 28%]
tests/test_platforms.py::test_telegram_unconfirmed_responses_are_failures[body1] PASSED [ 28%]
tests/test_platforms.py::test_telegram_unconfirmed_responses_are_failures[body2] PASSED [ 29%]
tests/test_platforms.py::test_telegram_forbidden_when_bot_is_not_admin PASSED [ 30%]
tests/test_platforms.py::test_linkedin_success_and_escaping PASSED       [ 30%]
tests/test_platforms.py::test_linkedin_success_without_post_id_is_a_failure PASSED [ 31%]
tests/test_platforms.py::test_http_errors_are_reported[401-Authentication failed (HTTP 401)-DevToPlatform] PASSED [ 31%]
tests/test_platforms.py::test_http_errors_are_reported[401-Authentication failed (HTTP 401)-MastodonPlatform] PASSED [ 32%]
tests/test_platforms.py::test_http_errors_are_reported[401-Authentication failed (HTTP 401)-BlueskyPlatform] PASSED [ 32%]
tests/test_platforms.py::test_http_errors_are_reported[401-Authentication failed (HTTP 401)-TelegramPlatform] PASSED [ 33%]
tests/test_platforms.py::test_http_errors_are_reported[401-Authentication failed (HTTP 401)-LinkedInPlatform] PASSED [ 33%]
tests/test_platforms.py::test_http_errors_are_reported[403-Access forbidden (HTTP 403)-DevToPlatform] PASSED [ 34%]
tests/test_platforms.py::test_http_errors_are_reported[403-Access forbidden (HTTP 403)-MastodonPlatform] PASSED [ 34%]
tests/test_platforms.py::test_http_errors_are_reported[403-Access forbidden (HTTP 403)-BlueskyPlatform] PASSED [ 35%]
tests/test_platforms.py::test_http_errors_are_reported[403-Access forbidden (HTTP 403)-TelegramPlatform] PASSED [ 35%]
tests/test_platforms.py::test_http_errors_are_reported[403-Access forbidden (HTTP 403)-LinkedInPlatform] PASSED [ 36%]
tests/test_platforms.py::test_http_errors_are_reported[429-Rate limit exceeded (HTTP 429)-DevToPlatform] PASSED [ 36%]
tests/test_platforms.py::test_http_errors_are_reported[429-Rate limit exceeded (HTTP 429)-MastodonPlatform] PASSED [ 37%]
tests/test_platforms.py::test_http_errors_are_reported[429-Rate limit exceeded (HTTP 429)-BlueskyPlatform] PASSED [ 37%]
tests/test_platforms.py::test_http_errors_are_reported[429-Rate limit exceeded (HTTP 429)-TelegramPlatform] PASSED [ 38%]
tests/test_platforms.py::test_http_errors_are_reported[429-Rate limit exceeded (HTTP 429)-LinkedInPlatform] PASSED [ 38%]
tests/test_platforms.py::test_http_errors_are_reported[500-API error (HTTP 500)-DevToPlatform] PASSED [ 39%]
tests/test_platforms.py::test_http_errors_are_reported[500-API error (HTTP 500)-MastodonPlatform] PASSED [ 40%]
tests/test_platforms.py::test_http_errors_are_reported[500-API error (HTTP 500)-BlueskyPlatform] PASSED [ 40%]
tests/test_platforms.py::test_http_errors_are_reported[500-API error (HTTP 500)-TelegramPlatform] PASSED [ 41%]
tests/test_platforms.py::test_http_errors_are_reported[500-API error (HTTP 500)-LinkedInPlatform] PASSED [ 41%]
tests/test_platforms.py::test_network_error_is_reported[DevToPlatform] PASSED [ 42%]
tests/test_platforms.py::test_network_error_is_reported[MastodonPlatform] PASSED [ 42%]
tests/test_platforms.py::test_network_error_is_reported[BlueskyPlatform] PASSED [ 43%]
tests/test_platforms.py::test_network_error_is_reported[TelegramPlatform] PASSED [ 43%]
tests/test_platforms.py::test_network_error_is_reported[LinkedInPlatform] PASSED [ 44%]
tests/test_platforms.py::test_timeout_is_reported[DevToPlatform] PASSED  [ 44%]
tests/test_platforms.py::test_timeout_is_reported[MastodonPlatform] PASSED [ 45%]
tests/test_platforms.py::test_timeout_is_reported[BlueskyPlatform] PASSED [ 45%]
tests/test_platforms.py::test_timeout_is_reported[TelegramPlatform] PASSED [ 46%]
tests/test_platforms.py::test_timeout_is_reported[LinkedInPlatform] PASSED [ 46%]
tests/test_platforms.py::test_unexpected_response_formats_are_failures[response0-DevToPlatform] PASSED [ 47%]
tests/test_platforms.py::test_unexpected_response_formats_are_failures[response0-MastodonPlatform] PASSED [ 47%]
tests/test_platforms.py::test_unexpected_response_formats_are_failures[response0-BlueskyPlatform] PASSED [ 48%]
tests/test_platforms.py::test_unexpected_response_formats_are_failures[response0-TelegramPlatform] PASSED [ 48%]
tests/test_platforms.py::test_unexpected_response_formats_are_failures[response0-LinkedInPlatform] PASSED [ 49%]
tests/test_platforms.py::test_unexpected_response_formats_are_failures[response1-DevToPlatform] PASSED [ 50%]
tests/test_platforms.py::test_unexpected_response_formats_are_failures[response1-MastodonPlatform] PASSED [ 50%]
tests/test_platforms.py::test_unexpected_response_formats_are_failures[response1-BlueskyPlatform] PASSED [ 51%]
tests/test_platforms.py::test_unexpected_response_formats_are_failures[response1-TelegramPlatform] PASSED [ 51%]
tests/test_platforms.py::test_unexpected_response_formats_are_failures[response1-LinkedInPlatform] PASSED [ 52%]
tests/test_platforms.py::test_unexpected_response_formats_are_failures[response2-DevToPlatform] PASSED [ 52%]
tests/test_platforms.py::test_unexpected_response_formats_are_failures[response2-MastodonPlatform] PASSED [ 53%]
tests/test_platforms.py::test_unexpected_response_formats_are_failures[response2-BlueskyPlatform] PASSED [ 53%]
tests/test_platforms.py::test_unexpected_response_formats_are_failures[response2-TelegramPlatform] PASSED [ 54%]
tests/test_platforms.py::test_unexpected_response_formats_are_failures[response2-LinkedInPlatform] PASSED [ 54%]
tests/test_platforms.py::test_secrets_are_redacted_from_error_messages[DevToPlatform] PASSED [ 55%]
tests/test_platforms.py::test_secrets_are_redacted_from_error_messages[MastodonPlatform] PASSED [ 55%]
tests/test_platforms.py::test_secrets_are_redacted_from_error_messages[BlueskyPlatform] PASSED [ 56%]
tests/test_platforms.py::test_secrets_are_redacted_from_error_messages[TelegramPlatform] PASSED [ 56%]
tests/test_platforms.py::test_secrets_are_redacted_from_error_messages[LinkedInPlatform] PASSED [ 57%]
tests/test_platforms.py::test_missing_credentials_make_no_http_call[DevToPlatform-DEVTO_API_KEY] PASSED [ 57%]
tests/test_platforms.py::test_missing_credentials_make_no_http_call[MastodonPlatform-MASTODON_ACCESS_TOKEN] PASSED [ 58%]
tests/test_platforms.py::test_missing_credentials_make_no_http_call[BlueskyPlatform-BLUESKY_APP_PASSWORD] PASSED [ 58%]
tests/test_platforms.py::test_missing_credentials_make_no_http_call[TelegramPlatform-TELEGRAM_BOT_TOKEN] PASSED [ 59%]
tests/test_platforms.py::test_missing_credentials_make_no_http_call[LinkedInPlatform-LINKEDIN_ACCESS_TOKEN] PASSED [ 60%]
tests/test_platforms.py::test_registry_builds_five_distinct_platforms PASSED [ 60%]
tests/test_platforms.py::test_build_title_removes_url_and_truncates PASSED [ 61%]
tests/test_platforms.py::test_escape_little_text PASSED                  [ 61%]
tests/test_platforms.py::test_utf8_byte_range PASSED                     [ 62%]
tests/test_posting_service.py::test_all_platforms_succeed PASSED         [ 62%]
tests/test_posting_service.py::test_one_platform_fails_and_others_succeed PASSED [ 63%]
tests/test_posting_service.py::test_multiple_platforms_fail PASSED       [ 63%]
tests/test_posting_service.py::test_all_platforms_fail PASSED            [ 64%]
tests/test_posting_service.py::test_missing_credentials_are_failed_not_success_and_make_no_attempt PASSED [ 64%]
tests/test_posting_service.py::test_every_platform_unconfigured_is_a_failure PASSED [ 65%]
tests/test_posting_service.py::test_authentication_error PASSED          [ 65%]
tests/test_posting_service.py::test_network_error_is_reported_without_internal_details PASSED [ 66%]
tests/test_posting_service.py::test_timeout_error PASSED                 [ 66%]
tests/test_posting_service.py::test_platform_exceeding_the_overall_deadline_is_failed_and_others_continue PASSED [ 67%]
tests/test_posting_service.py::test_unexpected_exception_inside_a_platform_is_contained PASSED [ 67%]
tests/test_posting_service.py::test_service_safety_net_when_post_message_itself_raises PASSED [ 68%]
tests/test_posting_service.py::test_result_format_is_consistent PASSED   [ 68%]
tests/test_posting_service.py::test_no_platforms_is_not_a_success PASSED [ 69%]
tests/test_posting_service.py::test_success_rule[5-5-expected0] PASSED   [ 70%]
tests/test_posting_service.py::test_success_rule[3-5-expected1] PASSED   [ 70%]
tests/test_posting_service.py::test_success_rule[1-5-expected2] PASSED   [ 71%]
tests/test_posting_service.py::test_success_rule[0-5-expected3] PASSED   [ 71%]
tests/test_posting_service.py::test_success_rule[0-0-expected4] PASSED   [ 72%]
tests/test_validation.py::test_valid_message_with_one_url PASSED         [ 72%]
tests/test_validation.py::test_valid_http_url PASSED                     [ 73%]
tests/test_validation.py::test_valid_https_url PASSED                    [ 73%]
tests/test_validation.py::test_url_with_path_and_trailing_period PASSED  [ 74%]
tests/test_validation.py::test_message_of_exactly_200_characters_is_valid PASSED [ 74%]
tests/test_validation.py::test_message_longer_than_200_characters PASSED [ 75%]
tests/test_validation.py::test_empty_message[] PASSED                    [ 75%]
tests/test_validation.py::test_empty_message[   ] PASSED                 [ 76%]
tests/test_validation.py::test_empty_message[\n\t ] PASSED               [ 76%]
tests/test_validation.py::test_message_with_no_url PASSED                [ 77%]
tests/test_validation.py::test_message_with_two_urls PASSED              [ 77%]
tests/test_validation.py::test_message_with_invalid_url[Visit example.com today] PASSED [ 78%]
tests/test_validation.py::test_message_with_invalid_url[Visit www.example.com today] PASSED [ 78%]
tests/test_validation.py::test_message_with_invalid_url[Visit ftp://example.com today] PASSED [ 79%]
tests/test_validation.py::test_message_with_invalid_url[Visit https://not-a-valid-url today] PASSED [ 80%]
tests/test_validation.py::test_message_with_invalid_url[Visit https:// today] PASSED [ 80%]
tests/test_validation.py::test_message_with_invalid_url[Visit http://exa_mple.com today] PASSED [ 81%]
tests/test_validation.py::test_platform_field_is_rejected PASSED         [ 81%]
tests/test_validation.py::test_missing_message_field PASSED              [ 82%]
tests/test_validation.py::test_message_must_be_a_string PASSED           [ 82%]
tests/test_validation.py::test_is_valid_url[https://example.com-True] PASSED [ 83%]
tests/test_validation.py::test_is_valid_url[http://example.com-True] PASSED [ 83%]
tests/test_validation.py::test_is_valid_url[https://sub.example.co.uk/path?q=1-True] PASSED [ 84%]
tests/test_validation.py::test_is_valid_url[example.com-False] PASSED    [ 84%]
tests/test_validation.py::test_is_valid_url[www.example.com-False] PASSED [ 85%]
tests/test_validation.py::test_is_valid_url[not-a-valid-url-False] PASSED [ 85%]
tests/test_validation.py::test_is_valid_url[https://localhost-False] PASSED [ 86%]
tests/test_validation.py::test_unicode_message_is_valid PASSED           [ 86%]
tests/test_validation.py::test_unicode_message_is_posted_as_is PASSED    [ 87%]
tests/test_validation.py::test_url_punctuation_and_parentheses[Read more at https://example.com/blog/post-1?ref=x.-https://example.com/blog/post-1?ref=x] PASSED [ 87%]
tests/test_validation.py::test_url_punctuation_and_parentheses[Visit https://example.com.-https://example.com] PASSED [ 88%]
tests/test_validation.py::test_url_punctuation_and_parentheses[See https://example.com)! Really.-https://example.com] PASSED [ 88%]
tests/test_validation.py::test_url_punctuation_and_parentheses[(https://example.com)-https://example.com] PASSED [ 89%]
tests/test_validation.py::test_url_punctuation_and_parentheses[See https://en.wikipedia.org/wiki/Python_(programming_language)-https://en.wikipedia.org/wiki/Python_(programming_language)] PASSED [ 90%]
tests/test_validation.py::test_url_punctuation_and_parentheses[Check https://example.com/a(b)c).-https://example.com/a(b)c] PASSED [ 90%]
tests/test_validation.py::test_suspicious_and_malformed_urls_are_rejected[Visit https://example.com:99999/path] PASSED [ 91%]
tests/test_validation.py::test_suspicious_and_malformed_urls_are_rejected[Visit https://example.com:abc/path] PASSED [ 91%]
tests/test_validation.py::test_suspicious_and_malformed_urls_are_rejected[Visit https://example.com:-1/path] PASSED [ 92%]
tests/test_validation.py::test_suspicious_and_malformed_urls_are_rejected[Visit https://exa_mple.com today] PASSED [ 92%]
tests/test_validation.py::test_suspicious_and_malformed_urls_are_rejected[Visit https://-example.com today] PASSED [ 93%]
tests/test_validation.py::test_suspicious_and_malformed_urls_are_rejected[Visit https://example..com today] PASSED [ 93%]
tests/test_validation.py::test_suspicious_and_malformed_urls_are_rejected[Visit https://example.-com today] PASSED [ 94%]
tests/test_validation.py::test_suspicious_and_malformed_urls_are_rejected[Visit https://localhost today] PASSED [ 94%]
tests/test_validation.py::test_suspicious_and_malformed_urls_are_rejected[Visit ftp://example.com today] PASSED [ 95%]
tests/test_validation.py::test_suspicious_and_malformed_urls_are_rejected[Visit example.com today] PASSED [ 95%]
tests/test_validation.py::test_suspicious_and_malformed_urls_are_rejected[Visit www.example.com today] PASSED [ 96%]
tests/test_validation.py::test_suspicious_and_malformed_urls_are_rejected[Visit https:// today] PASSED [ 96%]
tests/test_validation.py::test_is_valid_url_extended[https://example.com:8080/path-True] PASSED [ 97%]
tests/test_validation.py::test_is_valid_url_extended[https://example.com:80/-True] PASSED [ 97%]
tests/test_validation.py::test_is_valid_url_extended[https://sub.example.co.uk/path?q=1&x=2-True] PASSED [ 98%]
tests/test_validation.py::test_is_valid_url_extended[https://xn--nksb6a.example-True] PASSED [ 98%]
tests/test_validation.py::test_is_valid_url_extended[http://127.0.0.1-False] PASSED [ 99%]
tests/test_validation.py::test_is_valid_url_extended[https://example.com:0-True] PASSED [100%]

============================== warnings summary ===============================
C:\Users\Asus\AppData\Local\Programs\Python\Python312\Lib\site-packages\fastapi\testclient.py:1
  C:\Users\Asus\AppData\Local\Programs\Python\Python312\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
======================= 190 passed, 1 warning in 13.32s =======================

```

## API calls

```text
### GET /health
{"status":"healthy","service":"Automated Multi-Platform Posting System"}
### docs status: 200
### POST /posting (valid message, no credentials configured)
{
    "success": false,
    "message": "All platform posting attempts failed.",
    "results": [
        {
            "platform": "DEV Community",
            "status": "failed",
            "posted_url": null,
            "public_access": false,
            "date": null,
            "time": null,
            "error": "Platform credentials are not configured. Missing: DEVTO_API_KEY."
        },
        {
            "platform": "Mastodon",
            "status": "failed",
            "posted_url": null,
            "public_access": false,
            "date": null,
            "time": null,
            "error": "Platform credentials are not configured. Missing: MASTODON_INSTANCE_URL, MASTODON_ACCESS_TOKEN."
        },
        {
            "platform": "Bluesky",
            "status": "failed",
            "posted_url": null,
            "public_access": false,
            "date": null,
            "time": null,
            "error": "Platform credentials are not configured. Missing: BLUESKY_HANDLE, BLUESKY_APP_PASSWORD."
        },
        {
            "platform": "Telegram",
            "status": "failed",
            "posted_url": null,
            "public_access": false,
            "date": null,
            "time": null,
            "error": "Platform credentials are not configured. Missing: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID."
        },
        {
            "platform": "LinkedIn",
            "status": "failed",
            "posted_url": null,
            "public_access": false,
            "date": null,
            "time": null,
            "error": "Platform credentials are not configured. Missing: LINKEDIN_ACCESS_TOKEN, LINKEDIN_AUTHOR_URN."
        }
    ]
}
### POST /posting (no URL)  -> HTTP 422
{"success":false,"error":"Validation failed","details":[{"field":"message","message":"Message must contain exactly one URL."}]}
### POST /posting (two URLs) -> HTTP 422
{"success":false,"error":"Validation failed","details":[{"field":"message","message":"Message must contain exactly one URL."}]}
### POST /posting (over 200 chars) -> HTTP 422
{"success":false,"error":"Validation failed","details":[{"field":"message","message":"Message must not exceed 200 characters."}]}
### POST /posting (platform field) -> HTTP 422
{"success":false,"error":"Validation failed","details":[{"field":"platform","message":"Field 'platform' is not allowed. Platform selection is handled internally."}]}
```

## Server log for the same session

```text
INFO:     Will watch for changes in these directories: ['/home/claude/automated-multi-platform-posting']
INFO:     Uvicorn running on http://0.0.0.0:4000 (Press CTRL+C to quit)
INFO:     Started reloader process [PID] using StatReload
INFO:     Started server process [PID]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     127.0.0.1:PORT - "GET /health HTTP/1.1" 200 OK
INFO:     127.0.0.1:PORT - "GET /docs HTTP/1.1" 200 OK
2026-11-16 02:17:29,361 | WARNING | app.platforms.base | [DEV Community] posting failed: Platform credentials are not configured. Missing: DEVTO_API_KEY.
2026-11-16 02:17:29,361 | WARNING | app.platforms.base | [Mastodon] posting failed: Platform credentials are not configured. Missing: MASTODON_INSTANCE_URL, MASTODON_ACCESS_TOKEN.
2026-11-16 02:17:29,361 | WARNING | app.platforms.base | [Bluesky] posting failed: Platform credentials are not configured. Missing: BLUESKY_HANDLE, BLUESKY_APP_PASSWORD.
2026-11-16 02:17:29,361 | WARNING | app.platforms.base | [Telegram] posting failed: Platform credentials are not configured. Missing: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID.
2026-11-16 02:17:29,361 | WARNING | app.platforms.base | [LinkedIn] posting failed: Platform credentials are not configured. Missing: LINKEDIN_ACCESS_TOKEN, LINKEDIN_AUTHOR_URN.
2026-11-16 02:17:29,361 | INFO    | app.services.posting_service | Posting finished: 0 of 5 platforms succeeded
INFO:     127.0.0.1:PORT - "POST /posting HTTP/1.1" 200 OK
INFO:     127.0.0.1:PORT - "POST /posting HTTP/1.1" 422 Unprocessable Entity
INFO:     127.0.0.1:PORT - "POST /posting HTTP/1.1" 422 Unprocessable Entity
INFO:     127.0.0.1:PORT - "POST /posting HTTP/1.1" 422 Unprocessable Entity
INFO:     127.0.0.1:PORT - "POST /posting HTTP/1.1" 422 Unprocessable Entity
```
