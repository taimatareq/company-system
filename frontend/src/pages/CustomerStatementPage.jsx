import { useEffect, useState } from "react";
import { apiFetch } from "../api";
import { useTranslation } from "react-i18next";
import DateInput from "../components/common/DateInput";

function CustomerStatementPage() {
    const { t } = useTranslation();

  const [customers, setCustomers] = useState([]);
  const [invoices, setInvoices] = useState([]);
  const [payments, setPayments] = useState([]);
  const [returns, setReturns] = useState([]);
  const [customer, setCustomer] = useState("");
  const [fromDate, setFromDate] = useState("");
  const [toDate, setToDate] = useState("");
  const [invoiceFilter, setInvoiceFilter] = useState("");
  const loadData = () => {
    Promise.all([
      apiFetch("/customers/"),
      apiFetch("/sales-invoices/"),
      apiFetch("/sales-payments/"),
      apiFetch("/sales-returns/"),
    ])
      .then((responses) =>
        Promise.all(responses.map((res) => {
          if (!res.ok) {
            throw new Error("Failed to load statement data");
          }
          return res.json();
        }))
      )
      .then(([
        customersData,
        invoicesData,
        paymentsData,
        returnsData
      ]) => {
        setCustomers(
          Array.isArray(customersData)
            ? customersData
            : customersData.results || []
        );

        setInvoices(
        (
          Array.isArray(invoicesData)
            ? invoicesData
            : invoicesData.results || []
        ).filter((invoice) => invoice.is_applied === true)
      );

        setPayments(
          Array.isArray(paymentsData)
            ? paymentsData
            : paymentsData.results || []
        );

        setReturns(
          Array.isArray(returnsData)
            ? returnsData
            : returnsData.results || []
        );
      })
      .catch((err) => {
        console.error("Customer statement:", err);
      });
  };

  useEffect(() => {
    loadData();
  }, []);

  const selectedCustomer = customers.find(
    (c) => String(c.id) === String(customer)
  );

const customerInvoices = invoices.filter((invoice) => {
  if (String(invoice.customer) !== String(customer)) {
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

const customerPayments = payments.filter((payment) =>
  customerInvoices.some(
    (invoice) => String(invoice.id) === String(payment.invoice)
  )
);
const customerReturns = returns.filter((salesReturn) =>
  salesReturn.status === "confirmed" &&
  customerInvoices.some(
    (invoice) =>
      String(invoice.id) === String(salesReturn.invoice)
  )
);

    const customerInvoiceOptions = customer
    ? invoices.filter(
        (invoice) => String(invoice.customer) === String(customer)
        )
    : [];
  // const customerPayments = payments.filter(
  //   (payment) => String(payment.customer) === String(customer)
  // );
      if (customer) {
  console.table(
    customerInvoices.map((invoice) => {
      const invoicePayments = customerPayments.filter(
        (payment) =>
          String(payment.invoice) === String(invoice.id)
      );

      const invoiceReturns = customerReturns.filter(
        (salesReturn) =>
          String(salesReturn.invoice) === String(invoice.id)
      );

      const total = Number(invoice.total_amount_usd || 0);

      const paid = invoicePayments.reduce(
        (sum, payment) => sum + Number(payment.amount || 0),
        0
      );

      const returned = invoiceReturns.reduce(
        (sum, salesReturn) =>
          sum + Number(salesReturn.total_amount_usd || 0),
        0
      );

      const refunded = invoiceReturns.reduce(
        (sum, salesReturn) =>
          sum +
          (salesReturn.refunds || []).reduce(
            (s, refund) => s + Number(refund.amount || 0),
            0
          ),
        0
      );

      return {
        invoice: `SI-${String(invoice.id).padStart(4, "0")}`,
        payment_type: invoice.payment_type,
        status: invoice.status,
        total,
        paid,
        returned,
        refunded,
        balance: Number(
          (total - paid - returned + refunded).toFixed(2)
        ),
      };
        }).filter(
      (row) => row.status === "paid" && row.balance !== 0
    )
  );
}

    const allTransactions = [
      ...customerInvoices.map((invoice) => ({
        invoiceId: invoice.id,
        date: invoice.invoice_date,
        movement: "Sales Invoice",
        reference:
          invoice.invoice_number ||
          `SI${String(invoice.id).padStart(5, "0")}`,
        debit: Number(invoice.total_amount_usd || 0),
        credit: 0,
      })),

      ...customerPayments.map((payment) => ({
        invoiceId: payment.invoice,
        date: payment.payment_date,
        movement: "Payment",
        reference:
          payment.invoice_number || `Payment #${payment.id}`,
        debit: 0,
        credit: Number(payment.amount || 0),
      })),

      ...customerReturns.map((salesReturn) => ({
        invoiceId: salesReturn.invoice,
        date: salesReturn.confirmed_at || salesReturn.return_date,
        movement: "Sales Return",
        reference:
          `SR-${String(salesReturn.id).padStart(4, "0")}`,
        debit: 0,
        credit: Number(salesReturn.total_amount_usd || 0),
      })),

      ...customerReturns.flatMap((salesReturn) =>
        (salesReturn.refunds || []).map((refund) => ({
          invoiceId: salesReturn.invoice,
          date: refund.created_at,
          movement: "Sales Return Refund",
          reference:
            `SR-${String(salesReturn.id).padStart(4, "0")}`,
          debit: Number(refund.amount || 0),
          credit: 0,
        }))
      ),
    ].sort((a, b) => new Date(a.date) - new Date(b.date));

const getTransactionDate = (row) => row.date?.slice(0, 10);

const openingBalance = fromDate
  ? allTransactions
      .filter((row) => getTransactionDate(row) < fromDate)
      .reduce((sum, row) => sum + row.debit - row.credit, 0)
  : 0;

const transactions = allTransactions.filter((row) => {
  const rowDate = getTransactionDate(row);

  if (fromDate && rowDate < fromDate) return false;
  if (toDate && rowDate > toDate) return false;

  return true;
});

let runningBalance = openingBalance;

const statementRows = transactions.map((row) => {
  runningBalance += row.debit - row.credit;

  return {
    ...row,
    balance: runningBalance,
  };
});

const totalInvoices = statementRows
  .filter((row) => row.movement === "Sales Invoice")
  .reduce((sum, row) => sum + row.debit, 0);

const totalPayments = statementRows
  .filter((row) => row.movement === "Payment")
  .reduce((sum, row) => sum + row.credit, 0);

const totalReturns = statementRows
  .filter((row) => row.movement === "Sales Return")
  .reduce((sum, row) => sum + row.credit, 0);

const totalRefunds = statementRows
  .filter((row) => row.movement === "Sales Return Refund")
  .reduce((sum, row) => sum + row.debit, 0);

const currentBalance = Number((
  openingBalance +
  totalInvoices -
  totalPayments -
  totalReturns +
  totalRefunds
).toFixed(2));

const invoiceBalances = customerInvoices.map((invoice) => {
  const balance = allTransactions
    .filter((row) => {
      if (String(row.invoiceId) !== String(invoice.id)) {
        return false;
      }

      const rowDate = getTransactionDate(row);

      if (toDate && rowDate > toDate) {
        return false;
      }

      return true;
    })
    .reduce(
      (sum, row) => sum + row.debit - row.credit,
      0
    );

  return Number(balance.toFixed(2));
});

const customerDebt = Number(
  invoiceBalances
    .reduce((sum, balance) => sum + Math.max(0, balance), 0)
    .toFixed(2)
);

const debtToCustomer = Number(
  invoiceBalances
    .reduce((sum, balance) => sum + Math.max(0, -balance), 0)
    .toFixed(2)
);

const clearFilters = () => {
  setCustomer("");
  setInvoiceFilter("");
  setFromDate("");
  setToDate("");
};
  return (
  <>
    <div className="page-header">
      <div>
        <h1 className="page-title">{t("customer_statement")}</h1>
        <p className="page-subtitle">
          {t("customer_invoices_payments_balance")}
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
        value={customer}
        onChange={(e) => {
          setCustomer(e.target.value);
          setInvoiceFilter("");
        }}
      >
        <option value="">{t("select_customer_required")}</option>

        {customers.map((customer) => (
          <option key={customer.id} value={customer.id}>
            {customer.name}
          </option>
        ))}
      </select>

      <select
        value={invoiceFilter}
        onChange={(e) => setInvoiceFilter(e.target.value)}
        disabled={!customer}
      >
        <option value="">{t("all_invoices")}</option>

        {customerInvoiceOptions.map((invoice) => (
          <option key={invoice.id} value={invoice.id}>
            {invoice.invoice_number ||
              `SI${String(invoice.id).padStart(5, "0")}`}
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

    {!customer ? (
      <div
        className="card"
        style={{ padding: "32px", textAlign: "center" }}
      >
        {t("please_select_customer_statement")}
      </div>
    ) : (
      <>
        <div className="dashboard-grid">
          <div className="dashboard-card">
            <h3>{t("customer")}</h3>
            <strong>{selectedCustomer?.name || "-"}</strong>
          </div>

          <div className="dashboard-card">
            <h3>{t("total_sales")}</h3>
            <strong>${totalInvoices.toLocaleString("en-US")}</strong>
          </div>

          <div className="dashboard-card">
            <h3>{t("total_payments")}</h3>
            <strong>${totalPayments.toLocaleString("en-US")}</strong>
          </div>
          <div className="dashboard-card">
            <h3>{t("total_sales_returns")}</h3>
            <strong>${totalReturns.toLocaleString("en-US")}</strong>
          </div>

          <div className="dashboard-card">
            <h3>{t("total_sales_refunds")}</h3>
            <strong>${totalRefunds.toLocaleString("en-US")}</strong>
          </div>
          <div className="dashboard-card">
  <h3>{t("statement_opening_balance")}</h3>
  <strong>${openingBalance.toLocaleString("en-US")}</strong>
</div>

<div className="dashboard-card">
  <h3>{t("statement_closing_balance")}</h3>
  <strong>${currentBalance.toLocaleString("en-US")}</strong>
</div>

<div className="dashboard-card">
  <h3>{t("statement_customer_debt")}</h3>
  <strong>${customerDebt.toLocaleString("en-US")}</strong>
</div>

<div className="dashboard-card">
  <h3>{t("statement_debt_to_customer")}</h3>
  <strong>${debtToCustomer.toLocaleString("en-US")}</strong>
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
                <th>{t("statement_debit")}</th>
<th>{t("statement_credit")}</th>
                <th>{t("balance")}</th>
              </tr>
            </thead>

            <tbody>
              {statementRows.length === 0 ? (
                <tr>
                  <td
                    colSpan="6"
                    style={{
                      textAlign: "center",
                      padding: "32px",
                      color: "#6B7280",
                    }}
                  >
                    {t("no_statement_data")}
                  </td>
                </tr>
              ) : (
                [...statementRows].reverse().map((row, index) => (
                  <tr key={index}>
                    <td>{row.date?.slice(0, 10)}</td>
                    <td>
                      {t({
                        "Sales Invoice": "statement_sales_invoice",
                        "Payment": "statement_payment",
                        "Sales Return": "statement_sales_return",
                        "Sales Return Refund": "statement_sales_refund",
                      }[row.movement] || row.movement)}
                    </td>
                    <td>{row.reference}</td>
                    <td>${row.debit.toLocaleString("en-US")}</td>
                    <td>${row.credit.toLocaleString("en-US")}</td>
                    <td>${row.balance.toLocaleString("en-US")}</td>
                  </tr>
                ))
              )}
              {fromDate && (
  <tr
    style={{
      backgroundColor: "#f0f7f8",
      fontWeight: "bold",
    }}
  >
    <td>{fromDate}</td>
    <td>{t("statement_opening_balance")}</td>
    <td>—</td>
    <td>—</td>
    <td>—</td>
    <td>${openingBalance.toLocaleString("en-US")}</td>
  </tr>
)}
            </tbody>
          </table>
        </div>
      </>
    )}
  </>
);
}

export default CustomerStatementPage;