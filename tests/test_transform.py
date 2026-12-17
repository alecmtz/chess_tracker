import transform


def test_tournament_with_no_data_returns_empty():
    df = transform.tournament_dataframe({"123": None})
    result = transform.filter_tournaments(df, ["123"], start="2026-01-01", end="2026-01-31")
    assert result.empty
