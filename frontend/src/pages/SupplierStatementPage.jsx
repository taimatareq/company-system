import { useEffect, useState } from "react";
import { apiFetch } from "../api";
import { useTranslation } from "react-i18next";
import DateInput from "../components/common/DateInput";

function SupplierStatementPage() {
  const { t } = useTranslation();
  const [purchaseReturns, setPurchaseReturns] = useState([]);
  const [suppliers, setSuppliers] = useState([]);
  const [invoices, setInvoices] = useState([]);
  const [payments, setPayments] = useState([]);

  const [supplier, setSupplier] = useState("");
  const [invoiceFilter, setInvoiceFilter] = useState("");
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");

  const loadData = () => {
  Promise.all([
    apiFetch("/suppliers/"),
    apiFetch("/purchase-invoices/"),
    apiFetch("/purchase-payments/"),
    apiFetch("/purchase-returns/"),
  ])
    .then((responses) =>
      Promise.all(
        responses.map((res) => {
          if (!res.ok) {
            throw new Error("Failed to load supplier statement");
          }
          return res.json();
        })
      )
    )
    .then(([suppliersData, invoicesData, paymentsData, returnsData]) => {
      setSuppliers(
        Array.isArray(suppliersData)
          ? suppliersData
          : suppliersData.results || []
      );

      setInvoices(
        Array.isArray(invoicesData)
          ? invoicesData
          : invoicesData.results || []
      );

      setPayments(
        Array.isArray(paymentsData)
          ? paymentsData
          : paymentsData.results || []
      );

      setPurchaseReturns(
        Array.isArray(returnsData)
          ? returnsData
          : returnsData.results || []
      );
    })
    .catch((error) => {
      console.error("Error loading supplier statement:", error);
    });
};

  useEffect(() => {
    loadData();
  }, []);

const selectedSupplier = suppliers.find(
    (s) => String(s.id) === String(supplier)
  );
const supplierInvoices = invoices.filter((invoice) => {
  if (!selectedSupplier) {
    return false;
  }

  if (invoice.supplier !== selectedSupplier.name) {
    return false;
  }

  if (
    invoiceFilter &&
    String(invoice.id) !== String(invoiceFilter)
  ) {
    return false;
  }

  return true;
});

const supplierPayments = payments.filter((payment) => {
  if (String(payment.supplier) !== String(supplier)) {
    return false;
  }

  if (
    invoiceFilter &&
    String(payment.invoice) !== String(invoiceFilter)
  ) {
    return false;
  }

  return true;
});

const supplierInvoiceOptions = selectedSupplier
  ? invoices.filter(
      (invoice) =>
        invoice.supplier === selectedSupplier.name
    )
  : [];
const supplierReturns = purchaseReturns.filter(
  (purchaseReturn) =>
    purchaseReturn.status === "confirmed" &&
    supplierInvoices.some(
      (invoice) =>
        Number(invoice.id) === Number(purchaseReturn.invoice)
    )
);
const automaticCashPayments = supplierPayments.filter(
  (payment) =>
    payment.notes === "Automatic cash purchase payment"
);

const allTransactions = [
  // فواتير المشتريات
  ...supplierInvoices.map((invoice) => ({
    invoiceId: invoice.id,
    date: invoice.invoice_date,
    movement: "Purchase Invoice",
    reference:
      invoice.invoice_number ||
      `PI-${String(invoice.id).padStart(4, "0")}`,
    debit: Number(invoice.total_amount_usd || 0),
    credit: 0,
  })),

  // تسوية الفواتير النقدية القديمة فقط
  ...supplierInvoices
    .filter(
      (invoice) =>
        invoice.payment_type === "cash" &&
        !automaticCashPayments.some(
          (payment) =>
            String(payment.invoice) === String(invoice.id)
        )
    )
    .map((invoice) => ({
      invoiceId: invoice.id,
      date: invoice.invoice_date,
      movement: "Supplier Payment",
      isCashSettlement: true,
      reference:
        invoice.invoice_number ||
        `PI-${String(invoice.id).padStart(4, "0")}`,
      debit: 0,
      credit: Number(invoice.total_amount_usd || 0),
    })),

  // الدفعات الفعلية
  ...supplierPayments
    .filter((payment) =>
      supplierInvoices.some(
        (invoice) =>
          String(invoice.id) === String(payment.invoice) &&
          (
            invoice.payment_type === "credit" ||
            (
              invoice.payment_type === "cash" &&
              payment.notes === "Automatic cash purchase payment"
            )
          )
      )
    )
    .map((payment) => ({
      invoiceId: payment.invoice,
      date: payment.payment_date,
      movement: "Supplier Payment",
      isCashSettlement:
        payment.notes === "Automatic cash purchase payment",
      reference:
        supplierInvoices.find(
          (invoice) =>
            String(invoice.id) === String(payment.invoice)
        )?.invoice_number ||
        `PI-${String(payment.invoice).padStart(4, "0")}`,
      debit: 0,
      credit: Number(payment.amount || 0),
    })),
    // مرتجعات المشتريات المؤكدة
  ...supplierReturns.map((purchaseReturn) => ({
    invoiceId: purchaseReturn.invoice,
    date:
      purchaseReturn.confirmed_at ||
      purchaseReturn.return_date,
    movement: "Purchase Return",
    reference:
      `PR-${String(purchaseReturn.id).padStart(4, "0")}`,
    debit: 0,
    credit: Number(purchaseReturn.total_amount_usd || 0),
  })),

  // المبالغ المستردة من المورد
  ...supplierReturns.flatMap((purchaseReturn) =>
    (purchaseReturn.refunds || []).map((refund) => ({
      invoiceId: purchaseReturn.invoice,
      date: refund.created_at,
      movement: "Supplier Refund",
      reference:
        `PR-${String(purchaseReturn.id).padStart(4, "0")}`,
      debit: Number(refund.amount || 0),
      credit: 0,
    }))
  ),
];
const openingBalance = fromDate
  ? allTransactions
      .filter((row) => String(row.date || "").slice(0,10) < fromDate)
      .reduce((sum, row) => sum + row.debit - row.credit, 0)
  : 0;

const transactions = allTransactions
.filter((row) => {
  const rowDay = String(row.date || "").slice(0,10);

  if (fromDate) {
    if (rowDay < fromDate) return false;
  }

  if (toDate) {
    if (rowDay > toDate) return false;
  }

  return true;
})
.sort((a, b) => {
  const aDay = String(a.date || "").slice(0, 10);
  const bDay = String(b.date || "").slice(0, 10);

  if (aDay !== bDay) {
    return aDay.localeCompare(bDay);
  }

  if (Number(a.invoiceId) !== Number(b.invoiceId)) {
    return Number(a.invoiceId) - Number(b.invoiceId);
  }

  const movementOrder = {
    "Purchase Invoice": 0,
    "Supplier Payment": 1,
    "Purchase Return": 2,
    "Supplier Refund": 3,
  };

  if (a.movement === "Purchase Invoice") return -1;
  if (b.movement === "Purchase Invoice") return 1;

  return (
    new Date(a.date) - new Date(b.date) ||
    movementOrder[a.movement] - movementOrder[b.movement]
  );
});
let runningBalance = openingBalance;

const statementRows = transactions.map((row) => {
  runningBalance += row.debit - row.credit;

  return {
    ...row,
    balance: runningBalance,
  };
});

const totalPurchases = statementRows
  .filter((row) => row.movement === "Purchase Invoice")
  .reduce((sum, row) => sum + row.debit, 0);

const totalPayments = statementRows
  .filter((row) => row.movement === "Supplier Payment")
  .reduce((sum, row) => sum + row.credit, 0);

const totalReturns = statementRows
  .filter((row) => row.movement === "Purchase Return")
  .reduce((sum, row) => sum + row.credit, 0);

const totalRefunds = statementRows
  .filter((row) => row.movement === "Supplier Refund")
  .reduce((sum, row) => sum + row.debit, 0);

const currentBalance =
  openingBalance +
  totalPurchases -
  totalPayments -
  totalReturns +
  totalRefunds;

const clearFilters = () => {
  setSupplier("");
  setInvoiceFilter("");
  setFromDate("");
  setToDate("");
};
  return (
  <>
    <div className="page-header">
      <div>
        <h1 className="page-title">
          {t("supplier_statement")}
        </h1>

        <p className="page-subtitle">
          {t("supplier_statement_description")}
        </p>
      </div>

      <button
        className="back-btn"
        onClick={() => {
          localStorage.setItem("page", "reports");
          window.location.reload();
        }}
      >
        ← {t("back")}
      </button>
    </div>

    <div className="filters-container">

      <select
        value={supplier}
        onChange={(e) => {
          setSupplier(e.target.value);
          setInvoiceFilter("");
        }}
      >
        <option value="">
          {t("select_supplier")} *
        </option>

        {suppliers.map((supplier) => (
          <option
            key={supplier.id}
            value={supplier.id}
          >
            {supplier.name}
          </option>
        ))}
      </select>

      <select
        value={invoiceFilter}
        onChange={(e) =>
          setInvoiceFilter(e.target.value)
        }
        disabled={!supplier}
      >
        <option value="">
          {t("all_invoices")}
        </option>

        {supplierInvoiceOptions.map((invoice) => (
          <option
            key={invoice.id}
            value={invoice.id}
          >
            {invoice.invoice_number ||
              `PI${String(invoice.id).padStart(5, "0")}`}
          </option>
        ))}
      </select>

      <DateInput
        type="date"
        value={fromDate}
        onChange={(e) => setFromDate(e.target.value)}
      />

      <DateInput
        type="date"
        value={toDate}
        onChange={(e) => setToDate(e.target.value)}
      />
      <button
          className="clear-filters-btn"
        onClick={clearFilters}
      >
        {t("clear_filters")}
      </button>
    </div>

    <div className="dashboard-grid">

      <div className="dashboard-card">
        <h3>{t("supplier")}</h3>
        <strong>
          {selectedSupplier?.name || "-"}
        </strong>
      </div>
              <div className="dashboard-card">
        <h3>{t("opening_balance")}</h3>
        <strong>
          ${openingBalance.toLocaleString("en-US")}
        </strong>
      </div>
      <div className="dashboard-card">
        <h3>{t("total_purchases")}</h3>
        <strong>
          ${totalPurchases.toLocaleString("en-US")}
        </strong>
      </div>

      <div className="dashboard-card">
        <h3>{t("total_payments")}</h3>
        <strong>
          ${totalPayments.toLocaleString("en-US")}
        </strong>
      </div>
<div className="dashboard-card">
  <h3>{t("total_purchase_returns")}</h3>
  <strong>
    ${totalReturns.toLocaleString("en-US")}
  </strong>
</div>

<div className="dashboard-card">
  <h3>{t("total_supplier_refunds")}</h3>
  <strong>
    ${totalRefunds.toLocaleString("en-US")}
  </strong>
</div>
      <div className="dashboard-card">
        <h3>{t("closing_balance")}</h3>
        <strong>
          ${currentBalance.toLocaleString("en-US")}
        </strong>
      </div>

    </div>

    <br />

    <div className="card table-wrapper">
      <table>
        <thead>
          <tr>
            <th>{t("date")}</th>
            <th>{t("movement")}</th>
            <th>{t("reference")}</th>
            <th>{t("debit")}</th>
            <th>{t("supplier_statement_paid_column")}</th>
            <th>{t("balance")}</th>
          </tr>
        </thead>

        <tbody>
  {selectedSupplier && fromDate && (
    <tr style={{ backgroundColor: "#eaf7f7", fontWeight: "bold" }}>
      <td>{fromDate}</td>
      <td>{t("opening_balance")}</td>
      <td>—</td>
      <td>—</td>
      <td>—</td>
      <td>${openingBalance.toLocaleString("en-US")}</td>
    </tr>
  )}

  {statementRows.length === 0 ? (
            <tr>
              <td
                colSpan="6"
                style={{
                  textAlign: "center",
                  padding: "32px",
                }}
              >
                {t("no_statement_data")}
              </td>
            </tr>
          ) : (
            statementRows.map((row, index) => (
              <tr key={index}>
                <td>{row.date?.slice(0, 10)}</td>
                <td>
  {t(
    row.movement === "Purchase Invoice"
      ? "supplier_statement_purchase_invoice"
      : row.movement === "Purchase Return"
      ? "supplier_statement_purchase_return"
      : row.movement === "Supplier Refund"
      ? "supplier_statement_supplier_refund"
      : row.isCashSettlement
      ? "supplier_statement_cash_settlement"
      : "supplier_statement_supplier_payment"
  )}
</td>
                <td>{row.reference}</td>
                <td>${row.debit.toLocaleString("en-US")}</td>
                <td>${row.credit.toLocaleString("en-US")}</td>
                <td>${row.balance.toLocaleString("en-US")}</td>
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>

    <br />
  </>
);
}

export default SupplierStatementPage;