import pytest

from app.core.config import Settings
from app.core.scoring import EngineScores, Label, fuse, label_for

S = Settings(_env_file=None)


def test_default_weights_match_spec():
    assert (S.weight_classifier, S.weight_statistics, S.weight_structure) == (0.6, 0.3, 0.1)


def test_fuse_weighted_average():
    assert fuse(EngineScores(1.0, 0.0, 0.0), S) == pytest.approx(0.6)
    assert fuse(EngineScores(0.0, 1.0, 0.0), S) == pytest.approx(0.3)
    assert fuse(EngineScores(0.5, 0.5, 0.5), S) == pytest.approx(0.5)


@pytest.mark.parametrize(
    ("score", "label"),
    [
        (0.39, Label.LIKELY_HUMAN),
        (0.40, Label.INCONCLUSIVE),
        (0.50, Label.INCONCLUSIVE),
        (0.60, Label.INCONCLUSIVE),
        (0.61, Label.LIKELY_AI),
    ],
)
def test_inconclusive_band(score, label):
    assert label_for(score, S) is label


def test_retention_cannot_exceed_15_days():
    with pytest.raises(ValueError):
        Settings(_env_file=None, raw_text_retention_days=30)


def test_secrets_not_in_repr():
    s = Settings(_env_file=None, supabase_service_role_key="super-secret-value")
    assert "super-secret-value" not in repr(s)
