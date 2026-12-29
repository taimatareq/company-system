import { calculateSalesDiscount } from "./salesDiscount";

// Same figures as the backend tests (sales/test_discount.py):
// SI-0081 lines sum to 92.4113 USD / 14508.5741 SYP at rate 157.
const base = {
  subtotalUsd: "92.4113",
  subtotalSyp: "14508.5741",
  rate: "157",
};

const fixed = (r) => ({
  subtotalUsd: r.subtotalUsd.toFixed(2),
  discountUsd: r.discountUsd.toFixed(2),
  discountSyp: r.discountSyp.toFixed(2),
  totalUsd: r.totalUsd.toFixed(2),
  totalSyp: r.totalSyp.toFixed(2),
  error: r.error,
});

describe("calculateSalesDiscount", () => {
  test("no discount keeps the rounded subtotal", () => {
    expect(fixed(calculateSalesDiscount({ ...base, type: "none", value: "" }))).toEqual({
      subtotalUsd: "92.41",
      discountUsd: "0.00",
      discountSyp: "0.00",
      totalUsd: "92.41",
      totalSyp: "14508.57",
      error: null,
    });
  });

  test("amount discount matches the server", () => {
    expect(fixed(calculateSalesDiscount({ ...base, type: "amount", value: "2.41" }))).toEqual({
      subtotalUsd: "92.41",
      discountUsd: "2.41",
      discountSyp: "378.37",
      totalUsd: "90.00",
      totalSyp: "14130.20",
      error: null,
    });
  });

  test("percent discount rounds once, half up", () => {
    expect(fixed(calculateSalesDiscount({ ...base, type: "percent", value: "10" }))).toEqual({
      subtotalUsd: "92.41",
      discountUsd: "9.24",
      discountSyp: "1450.68",
      totalUsd: "83.17",
      totalSyp: "13057.89",
      error: null,
    });
  });

  test.each([
    ["amount", "", "discount_must_be_positive"],
    ["amount", "0", "discount_must_be_positive"],
    ["amount", "-1", "discount_must_be_positive"],
    ["amount", "abc", "discount_must_be_positive"],
    ["amount", "1.005", "discount_max_two_decimals"],
    ["amount", "92.41", "discount_below_total"],
    ["amount", "100", "discount_below_total"],
    ["percent", "100", "discount_percent_below_100"],
    ["percent", "0", "discount_must_be_positive"],
  ])("%s %p is rejected with %s and no discount applied", (type, value, error) => {
    const r = calculateSalesDiscount({ ...base, type, value });
    expect(r.error).toBe(error);
    expect(r.discountUsd.toFixed(2)).toBe("0.00");
    expect(r.totalUsd.toFixed(2)).toBe("92.41");
  });
});
