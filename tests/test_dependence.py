import numpy as np

from tsfm_hier.dependence import cluster_bootstrap, m5_factors, tourism_factors


def test_tourism_factors():
    f = tourism_factors(["TotalAll", "TotalHol", "AAll", "ABAHol", "GBBOth"])
    assert list(f["geo"]) == ["Total", "Total", "A", "A", "G"]
    assert list(f["prod"]) == ["All", "Hol", "All", "Hol", "Oth"]


def test_m5_factors():
    ids = [
        "Total",
        "CA",
        "CA_1",
        "FOODS",
        "FOODS_1",
        "CA/FOODS",
        "CA_1/FOODS_1_019",
        "FOODS_1_019",
        "TX/HOBBIES_2_001",
    ]
    f = m5_factors(ids)
    assert list(f["geo"]) == [
        "Total",
        "CA*",
        "CA_1",
        "Total",
        "Total",
        "CA*",
        "CA_1",
        "Total",
        "TX*",
    ]
    assert list(f["prod"]) == [
        "All",
        "All",
        "All",
        "FOODS*",
        "FOODS_1",
        "FOODS*",
        "FOODS_1",
        "FOODS_1",
        "HOBBIES_2",
    ]


def test_cluster_bootstrap_wider_with_shared_shocks():
    # 20 clusters of 10 series sharing a cluster shock: the subtree interval must be wider.
    rng = np.random.default_rng(0)
    O, G, k = 8, 20, 10
    shock = np.repeat(rng.normal(0, 0.3, G), k)
    A = 1.0 + shock + rng.normal(0, 0.05, (O, G * k))
    B = np.ones((O, G * k))
    f = tourism_factors([f"{chr(65 + g % 7)}{g:02d}{i}Hol" for g in range(G) for i in range(k)])
    f["geo"] = np.repeat(np.arange(G), k).astype(str)
    iid = cluster_bootstrap(A, B, f, "iid", 2000, 1)
    sub = cluster_bootstrap(A, B, f, "subtree", 2000, 1)
    assert np.isclose(iid["ratio"], A.sum() / B.sum())
    assert (sub["hi"] - sub["lo"]) > 2 * (iid["hi"] - iid["lo"])
