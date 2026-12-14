import transform


def test_tournament_with_no_data_returns_empty():
    df = transform.tournament_dataframe({"123": None})
    result = transform.filter_recent_tournaments(df, ["123"])
    assert result.empty
