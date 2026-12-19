import Decimal from "decimal.js";

export const MoneyDecimal = Decimal.clone({
  precision: 50,
  rounding: Decimal.ROUND_HALF_UP,
});

export const toDecimal = (value) => {
  return new MoneyDecimal(value ?? 0);
};

export const formatDecimal = (value, decimals = 4) => {
  if (value === "" || value === null || value === undefined) {
    return "";
  }

  try {
    const number = toDecimal(value);

    if (!number.isFinite()) {
      return "";
    }

    return number
      .toDecimalPlaces(decimals, MoneyDecimal.ROUND_HALF_UP)
      .toFixed();
  } catch {
    return "";
  }
};