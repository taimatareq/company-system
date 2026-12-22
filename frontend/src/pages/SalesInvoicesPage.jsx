import { useEffect, useState } from "react";
import { apiFetch } from "../api";
import { useTranslation } from "react-i18next";
import { invoiceStatusKey } from "../invoiceStatus";

const API_URL = "http://127.0.0.1:8000/api";

function SalesInvoicesPage({
  setPage,
  setSelectedSalesInvoice,
}) {
  const { t } = useTranslation();

  const [invoices, setInvoices] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [selectedStatus, setSelectedStatus] = useState("all");
  const [selectedPaymentType, setSelectedPaymentType] = useState("all");
  useEffect(() => {

    const token = sessionStorage.getItem("access_token");

    apiFetch("/sales-invoices/")
      .then((res) => res.json())
      .then((data) => {

        setInvoices(
          Array.isArray(data)
            ? data
            : data.results || []
        );

        setLoading(false);
      })
      .catch((err) => {
        console.error(err);
        setLoading(false);
      });

  }, []);
const filteredInvoices = invoices.filter((invoice) => {
  const searchText = search.trim().toLowerCase();

  const invoiceNumber = `SI-${String(invoice.id).padStart(4, "0")}`.toLowerCase();

  const matchesSearch =
    invoiceNumber.includes(searchText) ||
    String(invoice.id).includes(searchText) ||
    invoice.customer_name
      ?.toLowerCase()
      .includes(searchText) ||
    invoice.warehouse_name
      ?.toLowerCase()
      .includes(searchText) ||

    invoice.cash_box_name
      ?.toLowerCase()
      .includes(searchText);

  const matchesStatus =
    selectedStatus === "all" ||
    invoice.status === selectedStatus;

  const matchesPaymentType =
    selectedPaymentType === "all" ||
    invoice.payment_type === selectedPaymentType;

  return (
    matchesSearch &&
    matchesStatus &&
    matchesPaymentType
  );
});
const [currentPage, setCurrentPage] = useState(1);

const itemsPerPage = 5;

const totalPages = Math.ceil(
  filteredInvoices.length / itemsPerPage
);

const startIndex =
  (currentPage - 1) * itemsPerPage;

const endIndex =
  startIndex + itemsPerPage;

const currentInvoices =
  filteredInvoices.slice(
    startIndex,
    endIndex
  );
  return (
  <>
    <div className="page-header">
      <div>
        <h1 className="page-title">
          {t("sales_invoices")}
        </h1>

        <p className="page-subtitle">
          {t("manage_sales_invoices")}
        </p>
      </div>

      <button
        className="add-btn"
        onClick={() => setPage("sales")}
      >
        {t("create_invoice")}
      </button>
    </div>

    <div className="table-header">
      <div className="search-box">
        <input
          type="text"
          placeholder={t("search_invoices")}
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      <div className="filter-buttons">
        {["all", "paid", "unpaid", "partial"].map((status) => (
          <button
            key={status}
            className={
              selectedStatus === status
                ? "filter-btn active"
                : "filter-btn"
            }
            onClick={() => setSelectedStatus(status)}
          >
            {status === "all"
              ? t("all_status")
              : t(status)}
          </button>
        ))}
      </div>

      <div className="filter-buttons">
        {["all", "cash", "credit"].map((type) => (
          <button
            key={type}
            className={
              selectedPaymentType === type
                ? "filter-btn active"
                : "filter-btn"
            }
            onClick={() => setSelectedPaymentType(type)}
          >
            {type === "all"
              ? t("all_payments")
              : t(type)}
          </button>
        ))}
      </div>
    </div>

    <div className="card table-wrapper">
      {loading ? (
        <p>{t("loading_invoices")}</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th>{t("invoice")}</th>
              <th>{t("customer")}</th>
              <th>{t("warehouse")}</th>
              <th>{t("cash_box")}</th>
              <th>{t("date")}</th>
              <th>{t("payment")}</th>
              <th>{t("status")}</th>
              <th>{t("total_usd")}</th>
              <th>{t("total_syp")}</th>
            </tr>
          </thead>

          <tbody>
            {currentInvoices.map((invoice) => (
              <tr key={invoice.id}>
                <td>
                  <span
                    className="invoice-link"
                    onClick={() => {
                      setSelectedSalesInvoice(invoice.id);
                      localStorage.setItem(
                        "selectedSalesInvoice",
                        invoice.id
                      );
                      setPage("sales-invoice-detail");
                    }}
                  >
                    SI-{String(invoice.id).padStart(4, "0")}
                  </span>
                </td>

                <td>{invoice.customer_name}</td>

                <td>{invoice.warehouse_name}</td>
                <td>{invoice.cash_box_name || "-"}</td>
                <td>
                  {new Date(
                    invoice.invoice_date
                  ).toLocaleDateString("en-GB")}
                </td>

                <td>{t(invoice.payment_type)}</td>

                <td>{t(invoiceStatusKey(invoice))}</td>

                <td>{invoice.total_amount_usd}</td>

                <td>{invoice.total_amount_syp}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      <div className="pagination">
        <button
          onClick={() =>
            setCurrentPage(currentPage - 1)
          }
          disabled={currentPage === 1}
        >
          {t("previous")}
        </button>

        <span>
          {t("page")} {currentPage} {t("of")}{" "}
          {totalPages || 1}
        </span>

        <button
          onClick={() =>
            setCurrentPage(currentPage + 1)
          }
          disabled={
            currentPage === totalPages ||
            totalPages === 0
          }
        >
          {t("next")}
        </button>
      </div>
    </div>
  </>
);
}

export default SalesInvoicesPage;