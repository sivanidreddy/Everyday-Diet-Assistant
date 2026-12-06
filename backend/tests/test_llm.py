from app.llm import clean_answer

def test_thinking_is_never_presented_as_answer():
    assert clean_answer('<think>internal text</think>Answer')=='Answer'
    assert clean_answer('internal text</think>Answer')=='Answer'
    assert clean_answer('<think>unfinished')==''
    assert clean_answer('Normal answer')=='Normal answer'
