"""Phrasing of the code-built verdict and insights (spec 004 US1, FR-001). The structure and every number come
from domain.verdict / domain.insights; this module only writes them in the conversation language, from the `report.*`
messages of `locales/<lang>.yaml` (spec 018 T314). Deterministic.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from automind.chat.domain.verdict.insights import Insight, InsightSet
from automind.chat.domain.verdict.verdict import MAX_BREAK_EVEN_YEARS, Limit, Verdict
from automind.shared.messages import has, say


def label(i: Insight, lang: str | None) -> str:
    """The insight's attribute in `lang` (`report.label.<attribute>`); an attribute without a message as named."""
    return _word("report.label", i.attribute, lang, i.label)


def _num(x: float, lang: str | None) -> str:
    s = f"{x:g}"
    return s.replace(".", ",") if (lang or "en")[:2] in ("ru", "es") else s


def suggestions_block(items: list[Any], names: Mapping[str, str], lang: str | None) -> dict[str, Any] | None:
    """One-click next steps (spec 004 FR-020). FIND_MISSING sends a "find it" request, the others a message."""
    out = []
    for i, sg in enumerate(items):
        label = say(f"report.suggestion.{sg.kind}", lang, car=names.get(sg.car_id or "", ""))
        req: dict[str, Any] = {"kind": "find" if sg.kind == "FIND_MISSING" else "message", "text": label}
        if sg.kind == "FIND_MISSING":
            req |= {"focus_cars": list(sg.focus_cars), "areas": list(sg.areas)}
        out.append({"id": f"s{i + 1}-{sg.kind.lower()}", "label": label, "request": req})
    return {"type": "suggestions", "items": out} if out else None


def tr(key: str, lang: str | None, **kw: Any) -> str:
    """The verdict message `report.<key>` in `lang` with `kw` filled in."""
    return say(f"report.{key}", lang, **kw)


def _thousands(value: float, lang: str | None) -> str:
    """48,500 in English; 48.500 in Spanish and Russian (as before)."""
    s = f"{value:,.0f}"
    return s if (lang or "en")[:2] == "en" else s.replace(",", ".")


thousands = _thousands


def fmt(value: float, unit: str, lang: str | None = None) -> str:
    if unit == "EUR":
        return f"€{_thousands(value, lang)}"
    if unit in ("L", "kg", "mm", "N·m", "kW", "km/h"):
        return f"{_thousands(value, lang)} {unit}"
    if unit == "%":
        return f"{value:.0f}%"
    return f"{_num(round(value, 2), lang)} {unit}".strip()


def reason_text(i: Insight, names: Mapping[str, str], lang: str | None) -> str:
    best = i.cars[0]
    other = next((c for c in i.cars if c.car_id not in i.tiers[0]), i.cars[-1])
    text = tr("better", lang, label=label(i, lang), car=names.get(best.car_id, best.car_id),
              value=fmt(best.value, i.unit, lang), other=names.get(other.car_id, other.car_id),
              other_value=fmt(other.value, i.unit, lang), diff=fmt(i.diff, i.unit, lang))  # fmt: skip
    if i.money_per_year:
        text += tr("money", lang, eur=_thousands(i.money_per_year, lang))
    return text


def area_label(area: str, lang: str | None) -> str:
    """A research area ("used_price") in `lang`; an area without a message in words."""
    return _word("report.area", area, lang, area.replace("_", " "))


def gap_text(gap: str, lang: str | None) -> str:
    """ "Mazda CX-5: price" in the chat's language."""
    car, sep, area = gap.rpartition(": ")
    return f"{car}{sep}{area_label(area, lang)}" if sep else area_label(gap, lang)


def _word(group: str, key: str, lang: str | None, missing: str) -> str:
    """The message `<group>.<key>` in `lang`, or `missing` when the catalogs have no such key."""
    return say(f"{group}.{key}", lang) if has(f"{group}.{key}") else missing


def limit_text(x: Limit, names: Mapping[str, str], lang: str | None) -> str:
    return tr(x.kind, lang, car=names.get(x.car_id, x.car_id), value=fmt(x.value_eur, "EUR", lang),
              limit=fmt(x.limit_eur, "EUR", lang))  # fmt: skip


def _headline(v: Verdict, s: InsightSet, names: Mapping[str, str], lang: str | None) -> str:
    if v.not_enough_data:
        return tr("no_data", lang)
    if s.single:
        return tr("single", lang, car=next(iter(names.values()), ""))
    if v.tie:
        return tr("tie", lang, cars=" / ".join(names.get(c, c) for c in v.tied_cars))
    if v.best_if_budget and v.best_if_budget == v.pick_car_id:
        return tr("best_if_budget", lang, car=names.get(v.pick_car_id or "", ""))
    return tr("pick", lang, car=names.get(v.pick_car_id or "", ""))


def profile_lines(v: Verdict, names: Mapping[str, str], lang: str | None, years: int | None = None) -> list[str]:
    """What the profile changes in this verdict (spec 007 FR-017..FR-019): limits, another profile's pick,
    the payback against the user's period, missing used data. Code facts only."""
    out = [limit_text(x, names, lang) for x in v.limits]
    if v.best_if_budget and v.pick_car_id and v.best_if_budget != v.pick_car_id:
        out.append(tr("moved_pick", lang, best=names.get(v.best_if_budget, ""), car=names.get(v.pick_car_id, "")))
    t = v.trade_off
    if years and t is not None and (t.break_even_years or t.no_payback):
        be = t.break_even_years or 0.0
        key = "within_period" if be and be <= years else "beyond_period"
        if t.no_payback or be > MAX_BREAK_EVEN_YEARS:
            key = "no_payback"
        out.append(tr(key, lang, years=years, car=names.get(t.gain_car, t.gain_car), be=_num(be, lang)))
    if (other := v.other_profile) is not None:
        focus = _word("report.focus", other.persona, lang, other.persona)
        out.append(tr("other_profile", lang, focus=focus, car=names.get(other.car_id, other.car_id)))
    for u in v.used_missing:
        miss = ", ".join(tr(f"miss_{m}", lang) for m in u.missing)
        out.append(tr("used_missing", lang, car=names.get(u.car_id, u.car_id), missing=miss))
    return out


def verdict_block(
    v: Verdict, s: InsightSet, names: Mapping[str, str], lang: str | None, years: int | None = None
) -> dict[str, Any]:
    """The verdict card (contracts/report-blocks-and-protocol.md). Every number is from the insights."""
    gaps = ", ".join(gap_text(g, lang) for g in v.gaps[:4])
    headline = _headline(v, s, names, lang)
    if v.different_needs:
        headline = tr("different", lang) + headline[0].lower() + headline[1:]
    reasons = [{"text": reason_text(i, names, lang), "insight_id": i.id}
               for i in (s.get(r) for r in v.reasons) if i is not None]  # fmt: skip
    return {
        "type": "verdict",
        "headline": headline,
        "pick_car_id": v.pick_car_id,
        "tie": v.tie,
        "reasons": reasons,
        "trade_off": _trade(v, s, names, lang, years),
        "confidence": v.confidence,
        "confidence_reason": tr(f"conf_{v.confidence_reason}", lang, gaps=gaps or "—"),
        "would_change": _would_change(v, s, names, lang),
        "gaps": [gap_text(g, lang) for g in v.gaps],
        "profile_notes": profile_lines(v, names, lang, years),
        "best_if_budget": v.best_if_budget,
    }


def _trade(v: Verdict, s: InsightSet, names: Mapping[str, str], lang: str | None,
           years: int | None = None) -> dict[str, Any] | None:  # fmt: skip
    """The trade-off line. A payback is stated only on total cost (running + value lost): the cheaper-to-run car
    that is still dearer over the period is said to be dearer, with both totals (chat 5821ac77)."""
    t = v.trade_off
    if t is None:
        return None
    gain, cost = s.get(t.gain), s.get(t.cost)
    if gain is None or cost is None:
        return None
    if gain.id == "tco_period" or cost.id == "tco_period":
        return _trade_total(t, gain, cost, s, names, lang, years)
    yearly = gain.money_per_year is not None or gain.id == "tco_per_year"
    numbers = [{"label": label(gain, lang), "value": round(gain.money_per_year or gain.diff, 0),
                "unit": "EUR/year" if yearly else gain.unit},
               {"label": label(cost, lang), "value": cost.diff, "unit": cost.unit}]  # fmt: skip
    text = tr("trade_plain", lang, gain_car=names.get(t.gain_car, t.gain_car), gain=label(gain, lang),
              cost_car=names.get(t.cost_car, t.cost_car), cost=label(cost, lang))  # fmt: skip
    return {"text": text, "numbers": numbers}


def _value(i: Insight, car: str) -> float | None:
    return next((c.value for c in i.cars if c.car_id == car), None)


def _trade_total(t: Any, gain: Insight, cost: Insight, s: InsightSet, names: Mapping[str, str], lang: str | None,
                 years: int | None) -> dict[str, Any] | None:  # fmt: skip
    period = gain if gain.id == "tco_period" else cost
    g_total, c_total = _value(period, t.gain_car), _value(period, t.cost_car)
    if g_total is None or c_total is None:
        return None
    yrs = years or 5
    common = {
        "gain_car": names.get(t.gain_car, t.gain_car),
        "cost_car": names.get(t.cost_car, t.cost_car),
        "years": yrs,
        "gain_total": fmt(g_total, "EUR", lang),
        "cost_total": fmt(c_total, "EUR", lang),
    }
    numbers = [{"label": label(period, lang), "value": g_total, "unit": "EUR"},
               {"label": label(period, lang), "value": c_total, "unit": "EUR"}]  # fmt: skip
    be = t.break_even_years
    if gain.id == "tco_period":  # the dearer-to-buy car is cheaper over the period: it pays back within it
        price = s.get("official_price_es")
        p_g = _value(price, t.gain_car) if price else None
        p_c = _value(price, t.cost_car) if price else None
        if p_g is None or p_c is None or not be:
            return {"text": tr("trade_plain", lang, gain=label(gain, lang), cost=label(cost, lang), **common),
                    "numbers": numbers}  # fmt: skip
        extra = abs(p_g - p_c)
        numbers += [{"label": label(price, lang), "value": extra, "unit": "EUR"},  # type: ignore[arg-type]
                    {"label": "break-even", "value": be, "unit": "years"}]  # fmt: skip
        return {"text": tr("trade_total", lang, extra=fmt(extra, "EUR", lang), be=_num(be, lang), **common),
                "numbers": numbers}  # fmt: skip
    saving = round(gain.money_per_year or gain.diff, 0)
    numbers.insert(0, {"label": label(gain, lang), "value": saving, "unit": "EUR/year"})
    if be and be <= MAX_BREAK_EVEN_YEARS:
        numbers.append({"label": "break-even", "value": be, "unit": "years"})
        text = tr("trade_late", lang, saving=fmt(saving, "EUR", lang), be=_num(be, lang), **common)
    else:
        text = tr("trade_never", lang, saving=fmt(saving, "EUR", lang), **common)
    return {"text": text, "numbers": numbers}


def _would_change(v: Verdict, s: InsightSet, names: Mapping[str, str], lang: str | None) -> str | None:
    w = v.would_change
    if w is None:
        return None
    car = names.get(w.car_id or "", w.car_id or "")
    if w.kind == "BREAK_EVEN" and w.years:
        return tr("wc_break_even_short" if w.shorter else "wc_break_even", lang, years=_num(w.years, lang), car=car)
    if w.kind == "PRIORITY" and w.insight_id:
        i = s.get(w.insight_id)
        return tr("wc_priority", lang, label=label(i, lang) if i else w.insight_id, car=car)
    if w.kind == "DATA" and w.gaps:
        return tr("wc_data", lang, gaps=", ".join(gap_text(g, lang) for g in w.gaps[:4]))
    return None


def insights_for_llm(
    s: InsightSet, v: Verdict, names: Mapping[str, str], lang: str | None, years: int | None = None
) -> dict[str, Any]:
    """What the writer receives first (FR-009): the verdict, the meaningful differences, and what is the same."""
    return {
        "verdict": verdict_block(v, s, names, lang, years),
        "meaningful_differences": [
            {
                "attribute": i.label,
                "text": reason_text(i, names, lang),
                "relevance": i.relevance,
                "confidence": i.confidence,
                "winner": names.get(i.better_car or "", None),
            }
            for i in s.meaningful()
        ],  # fmt: skip
        "about_the_same": [label(i, lang) for i in (s.get(t) for t in s.ties) if i is not None],
    }


# --- electrified cars (spec 006 T050): share, cost per 100 km, break-even ------------------------------------
def _e(key: str, lang: str | None, **kw: Any) -> str:
    return say(f"report.electric.{key}", lang, **kw)


def _money(x: float, lang: str | None) -> str:
    return _num(round(x, 2), lang)


def electric_lines(block: Mapping[str, Any] | None, break_even: Mapping[str, Any] | None,
                   names: Mapping[str, str], lang: str | None, *, years_said: bool = False) -> list[str]:  # fmt: skip
    """Sentences for the electrified cars, from the electric block and the break-even (numbers from code)."""
    out: list[str] = []
    for car in (block or {}).get("cars", []):
        name = names.get(car["car_id"], car["label"])
        v = car["values"]
        share = (v.get("electric_share") or {}).get("share")
        if share is not None and car.get("powertrain") != "BEV":
            km = (v.get("range") or {}).get("real_km")
            pct = f"{share * 100:.0f}"
            out.append(_e("share", lang, car=name, pct=pct, km=km) if km else
                       _e("share_no_range", lang, car=name, pct=pct))  # fmt: skip
        cost = v.get("cost_per_100km") or {}
        home, public = cost.get("home_eur"), cost.get("public_eur")
        if home is not None and public is not None:
            out.append(_e("cost", lang, car=name, home=_money(home, lang), public=_money(public, lang)))
        elif cost.get("used_eur") is not None:
            out.append(_e("cost_one", lang, car=name, eur=_money(cost["used_eur"], lang)))
    b = break_even or {}
    verdict = b.get("verdict")
    if verdict in ("YEARS", "NEVER", "ALREADY_CHEAPER", "CHEAPER_TO_BUY") and not (
        verdict == "YEARS" and years_said and not b.get("subsidy_eur")
    ):
        e = names.get(b["electrified_car_id"], b.get("electrified_label", ""))
        c = names.get(b["against_car_id"], b.get("against_label", ""))
        line = _e(verdict, lang, e=e, c=c, years=_num(b.get("years") or 0, lang))
        if verdict == "YEARS" and b.get("beyond_ownership") and b.get("ownership_years"):
            line += _e("beyond", lang, own=b["ownership_years"])
        if b.get("subsidy_eur"):  # the price trade-off above is without subsidies: say what this one counts
            first = line if (lang or "en")[:2] == "ru" else line[0].lower() + line[1:]
            line = _e("with_subsidy", lang, eur=_thousands(b["subsidy_eur"], lang)) + first
        out.append(line)
    return out
