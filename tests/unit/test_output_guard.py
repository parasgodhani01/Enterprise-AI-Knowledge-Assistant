from backend.guardrails.output_guard import (
    GroundingResult,
    verify_grounding
)


def test_grounded_answer(
    mock_llm,
    valid_question,
    sample_answer,
    sample_evidence
):

    mock_llm.with_structured_output.return_value.invoke.return_value = (
        GroundingResult(
            grounded=True,
            reason="Answer is supported by evidence."
        )
    )

    result = verify_grounding(
        llm=mock_llm,
        question=valid_question,
        answer=sample_answer,
        evidence=sample_evidence
    )

    assert result is True


def test_ungrounded_answer(
    mock_llm,
    valid_question,
    sample_evidence
):

    mock_llm.with_structured_output.return_value.invoke.return_value = (
        GroundingResult(
            grounded=False,
            reason="The refund period is unsupported."
        )
    )

    result = verify_grounding(
        llm=mock_llm,
        question=valid_question,
        answer="Customers can request refunds within 90 days.",
        evidence=sample_evidence
    )

    assert result is False


def test_grounding_model_called(
    mock_llm,
    valid_question,
    sample_answer,
    sample_evidence
):

    mock_llm.with_structured_output.return_value.invoke.return_value = (
        GroundingResult(
            grounded=True,
            reason="Supported answer."
        )
    )

    verify_grounding(
        llm=mock_llm,
        question=valid_question,
        answer=sample_answer,
        evidence=sample_evidence
    )

    mock_llm.with_structured_output.assert_called_once()

    mock_llm.with_structured_output.return_value.invoke.assert_called_once()