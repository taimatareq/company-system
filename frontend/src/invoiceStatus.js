import { toDecimal } from "./numberUtils";

// An invoice whose confirmed returns cover its whole value.
// Display only: the stored status stays "paid" (no remaining debt).
export const isFullyReturned = (invoice) => {
  if (!invoice) {
    return false;
  }

  try {
    return (
      toDecimal(invoice.total_returned).gt(0) &&
      toDecimal(invoice.net_total ?? invoice.total_amount_usd).lte(0)
    );
  } catch {
    return false;
  }
};

// Translation key for the invoice status shown to the user.
export const invoiceStatusKey = (invoice) =>
  isFullyReturned(invoice) ? "fully_returned" : invoice?.status;
