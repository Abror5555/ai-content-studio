"""Narx reestri: har sifat/o'lcham narxi alohida; jadvalda yo'q sifat uchun boshqa sifat narxi olinmaydi.

Qoida: `costs.usage_cost` faqat reestrda aniq yozilgan kalit uchun narx qaytaradi. Aks holda
(0, known=False) — taxminda "narxi noma'lum" va tasdiq so'raladi.
"""
from __future__ import annotations

import pytest

from ai_content_studio import costs, estimates, models
from ai_content_studio.services import gemini, omni, openai_images, seedance

ALL_RES = ["360p", "480p", "540p", "720p", "1080p", "2k", "4k"]
IMAGE_SIZES = ["1K", "2K", "4K", "8K"]
OPENAI_SIZES = ["1024x1024", "1536x1024", "1024x1536", "1536x864", "864x1536"]
QUALITIES = ["low", "medium", "high", "xhigh", "max", "ultra"]


def _models(kind: str) -> list[models.ModelSpec]:
    return [m for m in models.REGISTRY if m.price.get("kind") == kind]


def _cases(kind: str, table_key: str, keys: list[str]):
    out = []
    for m in _models(kind):
        table = m.price[table_key]
        for k in sorted(set(keys) | set(table)):
            out.append(pytest.param(m.id, k, table.get(k), id=f"{m.id}-{k}"))
    return out


def test_every_priced_kind_has_models():
    assert _models("per_second") and _models("video_tokens") and _models("per_image")


# --- per_second -------------------------------------------------------------------------------------
@pytest.mark.parametrize("model_id,res,rate", _cases("per_second", "per_second", ALL_RES))
def test_per_second_each_resolution(model_id, res, rate):
    usd, known = costs.usage_cost({"model": model_id, "seconds": 10, "resolution": res})
    if rate is None:
        assert (usd, known) == (0.0, False)
    else:
        assert known and usd == pytest.approx(10 * rate)


def test_omni_12_flash_official_prices():
    table = models.get("gemini-omni-1.2-flash").price["per_second"]
    assert table == {"360p": 0.0232, "720p": 0.0695, "1080p": 0.1043, "4k": 0.2085}
    usd = {r: costs.usage_cost({"model": "gemini-omni-1.2-flash", "seconds": 8, "resolution": r})[0] for r in table}
    assert len(set(usd.values())) == 4  # boshqa sifatlar 720p narxi bilan hisoblanmaydi
    assert costs.usage_cost({"model": "gemini-omni-1.2-flash", "seconds": 8, "resolution": "480p"}) == (0.0, False)


# --- video_tokens -----------------------------------------------------------------------------------
@pytest.mark.parametrize("model_id,res,rate", _cases("video_tokens", "per_m", ALL_RES))
def test_video_tokens_each_resolution(model_id, res, rate):
    usd, known = costs.usage_cost({"model": model_id, "seconds": 5, "resolution": res})
    if rate is None or res not in costs.RES_PIXELS:
        assert (usd, known) == (0.0, False)
    else:
        w, h = costs.RES_PIXELS[res]
        fps = models.get(model_id).price.get("fps", 24)
        assert known and usd == pytest.approx(w * h * fps * 5 / 1024 * rate / 1e6)


@pytest.mark.parametrize("model_id,res,expected", [
    # BytePlus narx sahifasidagi misollar: 5 s, 16:9, video kirishsiz
    ("dreamina-seedance-2-5-260628", "480p", 0.514),
    ("dreamina-seedance-2-5-260628", "720p", 1.156),
    ("dreamina-seedance-2-5-flash-261115", "480p", 0.34),
    ("dreamina-seedance-2-5-flash-261115", "720p", 0.76),
    ("dreamina-seedance-2-6-flash-261215", "720p", 0.51),
    ("dreamina-seedance-2-6-flash-261215", "1080p", 1.02),
])
def test_video_tokens_match_provider_examples(model_id, res, expected):
    usd, known = costs.usage_cost({"model": model_id, "seconds": 5, "resolution": res})
    assert known and usd == pytest.approx(expected, abs=0.006)


def test_video_tokens_use_reported_tokens_but_never_other_resolution():
    m = "dreamina-seedance-2-6-261215"
    assert costs.usage_cost({"model": m, "output_tokens": 1_000_000, "resolution": "1080p"}) == (12.80, True)
    assert costs.usage_cost({"model": m, "output_tokens": 1_000_000, "resolution": "480p"}) == (0.0, False)
    assert costs.usage_cost({"model": m, "output_tokens": 1_000_000}) == (0.0, False)


# --- per_image --------------------------------------------------------------------------------------
def _quality_cases():
    out = []
    for m in _models("per_image"):
        table = m.price.get("per_quality")
        if not table:
            continue
        for size in sorted(set(OPENAI_SIZES) | set(table)):
            for q in QUALITIES:
                out.append(pytest.param(m.id, size, q, (table.get(size) or {}).get(q), id=f"{m.id}-{size}-{q}"))
    return out


_per_image_cases = []
for _m in [m for m in _models("per_image") if "per_image" in m.price]:
    for _s in sorted(set(IMAGE_SIZES) | set(_m.price["per_image"])):
        _per_image_cases.append(pytest.param(_m.id, _s, _m.price["per_image"].get(_s), id=f"{_m.id}-{_s}"))


@pytest.mark.parametrize("model_id,size,each", _per_image_cases)
def test_per_image_size_table(model_id, size, each):
    usd, known = costs.usage_cost({"model": model_id, "images": 3, "size": size})
    if each is None:
        assert (usd, known) == (0.0, False)
    else:
        assert known and usd == pytest.approx(3 * each)


@pytest.mark.parametrize("model_id,size,quality,each", _quality_cases())
def test_per_quality_each_size_and_quality(model_id, size, quality, each):
    usd, known = costs.usage_cost({"model": model_id, "images": 1, "size": size, "quality": quality})
    if each is None:
        assert (usd, known) == (0.0, False)
    else:
        assert known and usd == pytest.approx(each)


def test_openai_app_sizes_16_9_and_9_16_are_unknown_not_wide():
    spec = models.get(models.resolve("image.openai"))
    assert openai_images.size_for(spec, "1:1") == "1024x1024"
    for ar in ("16:9", "9:16"):
        size = openai_images.size_for(spec, ar)
        assert size not in spec.price["per_quality"]
        assert costs.usage_cost({"model": spec.id, "size": size, "quality": "medium"}) == (0.0, False)
    # eski yozuvlar: shape="wide" endi narx bermaydi, "square" = 1024x1024
    assert costs.usage_cost({"model": spec.id, "shape": "wide", "quality": "medium"}) == (0.0, False)
    assert costs.usage_cost({"model": spec.id, "shape": "square", "quality": "medium"})[1] is True


def test_missing_quality_is_unknown():
    spec = models.get(models.resolve("image.openai"))
    assert costs.usage_cost({"model": spec.id, "size": "1024x1024"}) == (0.0, False)


# --- So'rov va taxmin bir xil sifatni ishlatadi --------------------------------------------------------
def test_resolution_for_matches_request_builders():
    omni_spec = models.get("gemini-omni-1.2-flash")
    for res in ALL_RES:
        body = omni.build_request(omni_spec, "x", resolution=res)
        assert body["response_format"]["resolution"] == models.resolution_for(omni_spec, res)
    for variant, role in seedance.VARIANT_ROLE.items():
        sd_spec = models.get(models.resolve(role))
        for res in ALL_RES:
            body = seedance.build_request("x", variant=variant, resolution=res)
            assert body["resolution"] == models.resolution_for(sd_spec, res)


def test_estimate_prices_resolution_actually_sent(settings_env):
    settings_env(GEMINI_API_KEY="g-test", BYTEPLUS_API_KEY="b-test")
    item = estimates.video("v", "Sahna 1", "omni", seconds=8, resolution="1080p")
    assert item.known and item.usd == pytest.approx(8 * 0.1043) and "→" not in item.label
    item = estimates.video("v", "Sahna 1", "omni", seconds=8, resolution="480p")  # Omni 480p qo'llamaydi
    assert item.label.endswith("(480p → 720p)") and item.usd == pytest.approx(8 * 0.0695)
    item = estimates.video("v", "Sahna 1", "seedance_flash", seconds=5, resolution="480p")
    assert item.known is False and item.usd == 0.0  # 2.6 Flash 480p narxi tasdiqlanmagan


def test_unknown_price_requires_approval_even_with_high_threshold(settings_env):
    settings_env(BYTEPLUS_API_KEY="b-test", COST_CONFIRM_ABOVE_USD="1000")
    items = [estimates.video("v", "Sahna 1", "seedance_flash", seconds=5, resolution="480p")]
    est = estimates.summarize(items)
    assert est["unknown_price_items"] == 1 and est["needs_approval"] is True
    with pytest.raises(Exception) as e:
        estimates.require(est, None)
    assert e.value.status_code == 409 and "noma'lum" in e.value.detail["message"]
    estimates.require(est, est["total_usd"])  # foydalanuvchi tasdiqladi


def test_gemini_image_estimate_uses_request_size(settings_env):
    settings_env(GEMINI_API_KEY="g-test")
    item = estimates.image("i", "Rasm", "gemini", aspect_ratio="16:9")
    spec = models.get(models.resolve("image.gemini"))
    assert gemini.IMAGE_SIZE == "1K" and item.known
    assert item.usd == pytest.approx(spec.price["per_image"]["1K"], abs=0.001)


def test_openai_image_estimate_square_known_wide_unknown(settings_env):
    settings_env(OPENAI_API_KEY="sk-test")
    sq = estimates.image("i", "Rasm", "openai", aspect_ratio="1:1", quality="high")
    wide = estimates.image("i", "Rasm", "openai", aspect_ratio="16:9", quality="high")
    assert sq.known and sq.usd > 0
    assert wide.known is False and wide.usd == 0.0
