import { invoiceStatusKey, isFullyReturned } from "./invoiceStatus";

describe("invoiceStatusKey", () => {
  test("fully returned invoice shows fully_returned (string values)", () => {
    const invoice = { status: "paid", total_returned: "30.37", net_total: "0.00" };
    expect(isFullyReturned(invoice)).toBe(true);
    expect(invoiceStatusKey(invoice)).toBe("fully_returned");
  });

  test("fully returned invoice shows fully_returned (numeric values)", () => {
    const invoice = { status: "paid", total_returned: 92.41, net_total: 0 };
    expect(invoiceStatusKey(invoice)).toBe("fully_returned");
  });

  test("partly returned invoice keeps its stored status", () => {
    const invoice = { status: "partial", total_returned: "10.12", net_total: "20.25" };
    expect(invoiceStatusKey(invoice)).toBe("partial");
  });

  test("invoice without returns keeps its stored status", () => {
    expect(invoiceStatusKey({ status: "paid", total_returned: "0.00", net_total: "22.35" })).toBe("paid");
    expect(invoiceStatusKey({ status: "unpaid" })).toBe("unpaid");
  });

  test("missing or invalid data falls back safely", () => {
    expect(isFullyReturned(null)).toBe(false);
    expect(invoiceStatusKey({ status: "paid", total_returned: "abc", net_total: "0" })).toBe("paid");
  });
});
