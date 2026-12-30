from back_end.tools.request_context import get_current_user_id, set_current_user_id


def test_request_context_set_and_get():
    assert get_current_user_id() is None
    set_current_user_id("u1")
    assert get_current_user_id() == "u1"

