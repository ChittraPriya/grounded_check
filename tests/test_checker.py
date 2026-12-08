from grounded_check.checker import check_answer


RETURN_POLICY = "Customers can return products within 30 days of purchase. Products must be unused and in original packaging."


def test_supported_case():
    result = check_answer(RETURN_POLICY, "Customers can return products within 30 days of purchase.")
    assert result["overall_verdict"] == "SUPPORTED"
    assert result["supported_count"] == 1


def test_unsupported_number_case():
    result = check_answer("Refunds are processed within 5 business days after return approval.",
                          "Refunds are processed within 2 business days.")
    assert result["overall_verdict"] == "UNSUPPORTED"
    assert result["claims"][0]["evidence"]


def test_partially_supported_case():
    result = check_answer(RETURN_POLICY, "Customers can return products within 30 days, and products must be unused.")
    assert result["overall_verdict"] == "PARTIALLY_SUPPORTED"


def test_empty_answer():
    result = check_answer(RETURN_POLICY, "  ")
    assert result["total_claims"] == 0
    assert result["overall_verdict"] == "UNSUPPORTED"


def test_empty_reference():
    result = check_answer("", "Refunds are made within 5 business days.")
    assert result["unsupported_count"] == 1


def test_contradictory_numbers_are_not_supported():
    result = check_answer("Refunds are processed within 5 business days.",
                          "Refunds are processed within 2 business days.")
    assert result["claims"][0]["verdict"] == "UNSUPPORTED"
    assert result["claims"][0]["evidence"]


def test_multiple_claims():
    result = check_answer("Returns allowed within 30 days. Refunds take 5 days.",
                          "Returns allowed within 30 days. Refunds take 5 days.")
    assert result["total_claims"] == 2


def test_negation_conflict():
    result = check_answer("Products must be unused.", "Products need not be unused.")
    assert result["claims"][0]["verdict"] == "UNSUPPORTED"
