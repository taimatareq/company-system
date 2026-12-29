import { MoneyDecimal, toDecimal } from "./numberUtils";

// Invoice-level sales discount (owner decision 2026-12-22).
// Mirrors sales/services.py calculate_invoice_discount and the invoice
// serializer: the subtotal is rounded once to 2 places, a percent is taken
// from the USD subtotal, the SYP discount is the USD discount times the rate,
// everything ROUND_HALF_UP. The server recomputes all of it.

const CENTS = 2;

const round2 = (value) =>
  toDecimal(value).toDecimalPlaces(CENTS, MoneyDecimal.ROUND_HALF_UP);

const parseValue = (raw) => {
  const text = String(raw ?? "").trim();
  if (text === "") return null;
  if (!/^\d+(\.\d*)?$|^\.\d+$/.test(text)) return undefined;
  return toDecimal(text);
};

/**
 * @param {object} args
 * @param {Decimal|string|number} args.subtotalUsd  unrounded sum of the lines
 * @param {Decimal|string|number} args.subtotalSyp  unrounded sum of the lines
 * @param {"none"|"amount"|"percent"} args.type
 * @param {string} args.value  what the user typed
 * @param {Decimal|string|number} args.rate  USD to SYP rate of the invoice
 * @returns {{subtotalUsd, subtotalSyp, discountUsd, discountSyp,
 *            totalUsd, totalSyp, error: string|null}}
 *   error is an i18n key, or null when the discount can be sent.
 */
export function calculateSalesDiscount({
  subtotalUsd,
  subtotalSyp,
  type,
  value,
  rate,
}) {
  const subUsd = round2(subtotalUsd || 0);
  const subSyp = round2(subtotalSyp || 0);
  const zero = toDecimal(0);

  const result = (discountUsd, discountSyp, error = null) => ({
    subtotalUsd: subUsd,
    subtotalSyp: subSyp,
    discountUsd,
    discountSyp,
    totalUsd: subUsd.minus(discountUsd),
    totalSyp: subSyp.minus(discountSyp),
    error,
  });

  if (!type || type === "none") return result(zero, zero);

  const parsed = parseValue(value);

  if (parsed === null) return result(zero, zero, "discount_must_be_positive");
  if (parsed === undefined || !parsed.isFinite()) {
    return result(zero, zero, "discount_must_be_positive");
  }
  if (parsed.decimalPlaces() > CENTS) {
    return result(zero, zero, "discount_max_two_decimals");
  }
  if (!parsed.gt(0)) return result(zero, zero, "discount_must_be_positive");
  if (type === "percent" && parsed.gte(100)) {
    return result(zero, zero, "discount_percent_below_100");
  }

  const discountUsd =
    type === "percent"
      ? round2(subUsd.times(parsed).dividedBy(100))
      : round2(parsed);

  const discountSyp = round2(discountUsd.times(toDecimal(rate || 0)));

  if (discountUsd.gte(subUsd)) {
    return result(zero, zero, "discount_below_total");
  }

  return result(discountUsd, discountSyp);
}

export default calculateSalesDiscount;
