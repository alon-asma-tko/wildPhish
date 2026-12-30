import pandas as pd

from app.pipeline import lexical, urls


def test_extract_row_domain():
    url, domain, ip = urls.extract_row("https://sub.example.co.uk/path/x")
    assert url.endswith("/path/x")
    assert domain == "example.co.uk"
    assert ip == ""


def test_extract_row_ip():
    _, domain, ip = urls.extract_row("http://192.168.0.1/admin")
    assert ip == "192.168.0.1"
    assert domain == ""


def test_lexical_features(tmp_path):
    src = tmp_path / "extracted_results.csv"
    pd.DataFrame(
        {
            "Original URL": ["https://example.com/a/b", "http://1.2.3.4/x"],
            "Domain": ["example.com", ""],
            "IP": ["", "1.2.3.4"],
        }
    ).to_csv(src, index=False)

    df = lexical.run(src, tmp_path)
    assert "URL Length" in df.columns
    assert "Digit count in host" in df.columns
    assert len(df) == 2
    assert (tmp_path / "extended_results_with_features.csv").exists()
    assert (tmp_path / "extra_features_stats.csv").exists()
