import notify from "../notify";
import { withSystemFonts } from "../receiptFonts";
import { useEffect, useState } from "react";
import { apiFetch } from "../api";
import { useTranslation } from "react-i18next";

function CashBoxesPage({
  setPage,
  setSelectedSalesInvoice,
}) {
  const { t, i18n } = useTranslation();
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [cashBoxes, setCashBoxes] = useState([]);
  const [branches, setBranches] = useState([]);
  const [editName, setEditName] = useState("");
  const [editBranch, setEditBranch] = useState("");
  const [name, setName] = useState("");
  const [branch, setBranch] = useState("");
  const [editingCashBox, setEditingCashBox] = useState(null);

  const [loading, setLoading] = useState(true);
  const [selectedCashBox, setSelectedCashBox] = useState(null);
  const [transactions, setTransactions] = useState([]);
  const [transactionsLoading, setTransactionsLoading] = useState(false);
  const loadData = () => {
  setLoading(true);

  Promise.all([
    apiFetch("/cashboxes/"),
    apiFetch("/branches/"),
  ])
    .then((responses) => {
      console.log(
        "CashBoxes status:",
        responses[0].status
      );

      console.log(
        "Branches status:",
        responses[1].status
      );

      return Promise.all(
        responses.map((res) => res.json())
      );
    })
    .then(([boxesData, branchesData]) => {
      console.log("CASH BOXES:", boxesData);
      console.log("BRANCHES:", branchesData);

      setCashBoxes(
        Array.isArray(boxesData)
          ? boxesData
          : boxesData?.results || []
      );

      setBranches(
        Array.isArray(branchesData)
          ? branchesData
          : branchesData?.results || []
      );
    })
    .catch((error) => {
      console.error(
        "Error loading CashBoxes page:",
        error
      );
    })
    .finally(() => {
      setLoading(false);
    });
};

  useEffect(() => {
    loadData();
  }, []);
  useEffect(() => {
  if (!selectedCashBox) return;

  const handleKeyDown = (event) => {
    if (event.key === "Escape") {
      setSelectedCashBox(null);
    }
  };

  const previousOverflow = document.body.style.overflow;
  document.body.style.overflow = "hidden";

  window.addEventListener("keydown", handleKeyDown);

  return () => {
    window.removeEventListener("keydown", handleKeyDown);
    document.body.style.overflow = previousOverflow;
  };
}, [selectedCashBox]);
  // const handleEditCashBox = (box) => {
  //   setEditingCashBox(box);
  //   setName(box.name);
  //   setBranch(String(box.branch));
  // };
  const handleEditCashBox = (box) => {
  setEditingCashBox(box);
  setEditName(box.name);
  setEditBranch(String(box.branch));
};
const handleUpdateCashBox = async () => {
  if (!editName.trim()) {
    notify.warning(t("please_enter_cash_box_name"));
    return;
  }

  if (!editBranch) {
    notify.warning(t("please_select_branch"));
    return;
  }

  try {
    const response = await apiFetch(
      `/cashboxes/${editingCashBox.id}/`,
      {
        method: "PATCH",
        body: JSON.stringify({
          name: editName.trim(),
          branch: Number(editBranch),
        }),
      }
    );

    const data = await response.json();

    if (!response.ok) {
      console.error("UPDATE CASH BOX ERROR:", data);
      notify.error(t("error_saving_cash_box"));
      return;
    }

    setEditingCashBox(null);
    setEditName("");
    setEditBranch("");

    await loadData();
  } catch (error) {
    console.error("Error updating cash box:", error);
    notify.error(t("error_saving_cash_box"));
  }
};
  const handleCreate = async () => {
  if (!name.trim()) {
    notify.warning(t("please_enter_cash_box_name"));
    return;
  }

  if (!branch) {
    notify.warning(t("please_select_branch"));
    return;
  }

  try {
    const response = await apiFetch("/cashboxes/", {
      method: "POST",
      body: JSON.stringify({
        name: name.trim(),
        branch: Number(branch),
        box_type: "cash",
      }),
    });

    const data = await response.json();

    if (!response.ok) {
      console.error(data);
      notify.apiError(data);
      return;
    }

    setName("");
    setBranch("");
    setShowCreateModal(false);
    await loadData();
  } catch (error) {
    console.error("Error creating cash box:", error);
    notify.error(t("error_creating_cash_box"));
  }
};
  const handleViewTransactions = async (box) => {
      setSelectedCashBox(box);
      setTransactionsLoading(true);

      try {
        const response = await apiFetch(
          `/cashbox-transactions/?cash_box=${box.id}`
        );

        const data = await response.json();
         console.log("SELECTED CASH BOX ID:", box.id);
          console.log("TRANSACTIONS RESPONSE:", data);
        const list = Array.isArray(data)
          ? data
          : data?.results || [];

        setTransactions(list);
      } catch (error) {
        console.error(
          "Error loading cash box transactions:",
          error
        );
        setTransactions([]);
      } finally {
        setTransactionsLoading(false);
      }
    };
   const getTransactionDescription = (description) => {
  if (!description) {
    return "-";
  }
  // Sales return cash refund
if (description.startsWith("Sales return refund #")) {
  const match = description.match(
    /^Sales return refund #(\d+) for invoice #(\d+)$/
  );

  if (match) {
    const [, returnId, invoiceId] = match;

    const returnNumber = `SR-${returnId.padStart(4, "0")}`;
    const invoiceNumber = `SI-${invoiceId.padStart(4, "0")}`;

    return i18n.resolvedLanguage?.startsWith("ar")
      ? `استرداد مرتجع ${returnNumber} - الفاتورة ${invoiceNumber}`
      : `Sales return refund ${returnNumber} - Invoice ${invoiceNumber}`;
  }
}
// Purchase return cash refund
if (description.startsWith("Purchase return refund #")) {
  const match = description.match(
    /^Purchase return refund #(\d+) for invoice #(\d+)$/
  );

  if (match) {
    const [, returnId, invoiceId] = match;

    const returnNumber =
      `PR-${returnId.padStart(4, "0")}`;

    const invoiceNumber =
      `PI-${invoiceId.padStart(4, "0")}`;

    return i18n.resolvedLanguage?.startsWith("ar")
      ? `استرداد من المورد ${returnNumber} - الفاتورة ${invoiceNumber}`
      : `Supplier refund ${returnNumber} - Invoice ${invoiceNumber}`;
  }
}
const cashPurchaseMatch = description.match(
  /^Cash purchase - Invoice PI-(\d+)$/
);

if (cashPurchaseMatch) {
  const invoiceNumber = `PI-${String(
    cashPurchaseMatch[1]
  ).padStart(4, "0")}`;

  return i18n.language.startsWith("ar")
    ? `شراء نقدي - الفاتورة ${invoiceNumber}`
    : `Cash purchase - Invoice ${invoiceNumber}`;
}
// Purchase payment format
if (description.startsWith("purchase_payment:")) {
  const match = description.match(
    /^purchase_payment:(\d+):(\d+)$/
  );

  if (match) {
    const [, paymentId, invoiceId] = match;

    const paymentNumber =
      `PR-${paymentId.padStart(4, "0")}`;

    const invoiceNumber =
      `PI-${invoiceId.padStart(4, "0")}`;

    return i18n.resolvedLanguage?.startsWith("ar")
      ? `دفعة مورد ${paymentNumber} - الفاتورة ${invoiceNumber}`
      : `Supplier payment ${paymentNumber} - Invoice ${invoiceNumber}`;
  }
}
  // New customer payment format
  if (description.startsWith("sales_payment:")) {
    const [, , invoiceId] = description.split(":");

    return `${t("customer_payment")} - ${t("invoice")} SI-${String(
      invoiceId
    ).padStart(4, "0")}`;
  }

  // New cash sale format
  if (description.startsWith("cash_sale:")) {
    const [, invoiceId] = description.split(":");

    return `${t("cash_sale")} - ${t("invoice")} SI-${String(
      invoiceId
    ).padStart(4, "0")}`;
  }

  // Expenses
  if (description.startsWith("expense:")) {
    const expenseId = description.split(":")[1];
    return `${t("expense")} #${expenseId}`;
  }

  // Old expense format
  if (description.startsWith("Expense #")) {
    const expenseId = description.replace("Expense #", "");
    return `${t("expense")} #${expenseId}`;
  }

  // Old customer payment format
  if (description.startsWith("Customer payment - Invoice ")) {
    const invoiceNumber = description.replace(
      "Customer payment - Invoice ",
      ""
    );

    return `${t("customer_payment")} - ${t("invoice")} ${invoiceNumber}`;
  }

  // Old cash sale format
  if (description.startsWith("Cash sale - Invoice ")) {
    const invoiceNumber = description.replace(
      "Cash sale - Invoice ",
      ""
    );

    return `${t("cash_sale")} - ${t("invoice")} ${invoiceNumber}`;
  }

  return description;
};


const handleTransactionClick = async (description) => {
  if (!description) return;
    // Expense -> printable voucher
  if (
    description.startsWith("expense:") ||
    description.startsWith("Expense #")
  ) {
    const match = description.match(
      /^(?:expense:|Expense #)(\d+)$/
    );

    if (!match) return;

    const expenseId = match[1];

    const lang = i18n.resolvedLanguage?.startsWith("ar")
      ? "ar"
      : "en";

    const printWindow = window.open("", "_blank");

    if (!printWindow) {
      notify.warning("يرجى السماح بفتح النوافذ المنبثقة");
      return;
    }

    try {
      const response = await apiFetch(
        `/expenses/${expenseId}/receipt/?lang=${lang}`
      );

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      const html = await response.text();

      printWindow.document.open();
      printWindow.document.write(withSystemFonts(html));
      printWindow.document.close();

    } catch (error) {
      console.error("Expense receipt error:", error);
      printWindow.close();
      notify.error("تعذر فتح سند المصروف.");
    }

    return;
  }
  // Sales return refund -> printable receipt
if (description.startsWith("Sales return refund #")) {
  const match = description.match(
    /^Sales return refund #(\d+) for invoice #(\d+)$/
  );

  if (!match) return;

  const returnId = match[1];

  const lang = i18n.resolvedLanguage?.startsWith("ar")
    ? "ar"
    : "en";

  const printWindow = window.open("", "_blank");

  if (!printWindow) {
    notify.warning("يرجى السماح بفتح النوافذ المنبثقة");
    return;
  }

  try {
    const response = await apiFetch(
      `/sales-returns/${returnId}/refund-receipt/?lang=${lang}`
    );

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }

    const html = await response.text();

    printWindow.document.open();
    printWindow.document.write(withSystemFonts(html));
    printWindow.document.close();
  } catch (error) {
    console.error("Refund receipt error:", error);
    printWindow.close();
    notify.error("تعذر فتح إيصال الاسترداد النقدي.");
  }

  return;
}
// Purchase return refund -> printable receipt
if (description.startsWith("Purchase return refund #")) {
  const match = description.match(
    /^Purchase return refund #(\d+) for invoice #(\d+)$/
  );

  if (!match) return;

  const returnId = match[1];

  const lang = i18n.resolvedLanguage?.startsWith("ar")
    ? "ar"
    : "en";

  const printWindow = window.open("", "_blank");

  if (!printWindow) {
    notify.warning(
      lang === "ar"
        ? "يرجى السماح بفتح النوافذ المنبثقة"
        : "Please allow pop-up windows."
    );
    return;
  }

  try {
    const response = await apiFetch(
      `/purchase-returns/${returnId}/refund-receipt/?lang=${lang}`
    );

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }

    const html = await response.text();

    printWindow.document.open();
    printWindow.document.write(withSystemFonts(html));
    printWindow.document.close();

  } catch (error) {
    console.error("Purchase refund receipt error:", error);

    printWindow.close();

    notify.error(
      lang === "ar"
        ? "تعذر فتح إيصال الاسترداد من المورد."
        : "Unable to open supplier refund receipt."
    );
  }

  return;
}
// Cash purchase -> receipt
const cashPurchaseMatch = description.match(
  /^Cash purchase - Invoice PI-(\d+)$/
);

if (cashPurchaseMatch) {
  const invoiceId = Number(cashPurchaseMatch[1]);

  const lang = (
    i18n.resolvedLanguage || i18n.language
  ).startsWith("ar") ? "ar" : "en";

  const receiptWindow = window.open("", "_blank");

  if (!receiptWindow) {
    notify.warning(
      lang === "ar"
        ? "يرجى السماح بالنوافذ المنبثقة."
        : "Please allow pop-up windows."
    );
    return;
  }

  try {
    const response = await apiFetch(
      `/purchase-invoices/${invoiceId}/cash-receipt/?lang=${lang}`
    );

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }

    const html = await response.text();

    receiptWindow.document.open();
    receiptWindow.document.write(withSystemFonts(html));
    receiptWindow.document.close();

  } catch (error) {
    console.error(error);
    receiptWindow.close();

    notify.error(
      lang === "ar"
        ? "تعذر فتح إيصال الشراء النقدي."
        : "Unable to open cash purchase receipt."
    );
  }

  return;
}
// Supplier payment -> receipt
if (description.startsWith("purchase_payment:")) {
  const match = description.match(
    /^purchase_payment:(\d+):(\d+)$/
  );

  if (!match) return;

  const paymentId = match[1];

  const lang = i18n.resolvedLanguage?.startsWith("ar")
    ? "ar"
    : "en";

  const printWindow = window.open("", "_blank");

  if (!printWindow) {
    notify.warning(
      lang === "ar"
        ? "يرجى السماح بفتح النوافذ المنبثقة"
        : "Please allow pop-up windows."
    );
    return;
  }

  try {
    const response = await apiFetch(
      `/purchase-payments/${paymentId}/receipt/?lang=${lang}`
    );

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }

    const html = await response.text();

    printWindow.document.open();
    printWindow.document.write(withSystemFonts(html));
    printWindow.document.close();

  } catch (error) {
    console.error("Purchase payment receipt error:", error);

    printWindow.close();

    notify.error(
      lang === "ar"
        ? "تعذر فتح إيصال دفعة المورد."
        : "Unable to open supplier payment receipt."
    );
  }

  return;
}
  // Customer payment -> receipt
  if (description.startsWith("sales_payment:")) {
    const [, paymentId] = description.split(":");

    const lang = i18n.resolvedLanguage?.startsWith("ar")
      ? "ar"
      : "en";

    const printWindow = window.open("", "_blank");

    if (!printWindow) {
      notify.warning("يرجى السماح بفتح النوافذ المنبثقة");
      return;
    }

    try {
      const response = await apiFetch(
        `/sales-payments/${paymentId}/receipt/?lang=${lang}`
      );

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      const html = await response.text();

      printWindow.document.open();
      printWindow.document.write(withSystemFonts(html));
      printWindow.document.close();
    } catch (error) {
      console.error("Receipt error:", error);
      printWindow.close();
      notify.error("تعذر فتح الإيصال. يرجى التحقق من صلاحيات المستخدم.");
    }

    return;
  }

    // Cash sale -> printable invoice
  if (
    description.startsWith("cash_sale:") ||
    description.startsWith("Cash sale - Invoice ")
  ) {
    const match = description.match(
      /^(?:cash_sale:|Cash sale - Invoice SI-)(\d+)$/
    );

    if (!match) return;

    const invoiceId = Number(match[1]);

    const lang = i18n.resolvedLanguage?.startsWith("ar")
      ? "ar"
      : "en";

    const printWindow = window.open("", "_blank");

    if (!printWindow) {
      notify.warning("يرجى السماح بفتح النوافذ المنبثقة");
      return;
    }

    try {
      const response = await apiFetch(
        `/sales-invoices/${invoiceId}/cash-receipt/?lang=${lang}`
      );

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      const html = await response.text();

      printWindow.document.open();
      printWindow.document.write(withSystemFonts(html));
      printWindow.document.close();

    } catch (error) {
      console.error("Cash sale receipt error:", error);
      printWindow.close();

      notify.error(
        lang === "ar"
          ? "تعذر فتح فاتورة البيع النقدي."
          : "Unable to open cash sale invoice."
      );
    }

    return;
  }
};
  return (
    <>
   <div className="page-header">
  <div>
    <h1 className="page-title">{t("cash_boxes")}</h1>
    <p className="page-subtitle">{t("manage_cash_boxes")}</p>
  </div>
</div>

<div className="page-actions">
  <button
    type="button"
    className="add-btn"
    onClick={() => {
      localStorage.setItem("page", "administration");
      window.location.reload();
    }}
  >
    {t("back")}
  </button>

  <button
    type="button"
    className="add-btn"
    onClick={() => setShowCreateModal(true)}  >
    {t("create_cash_box")}
  </button>
</div>

      {/* <div className="card">

        <div className="form-grid">

          <div className="form-group">
            <label>{t("cash_box_name")}</label>

            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder={t("cash_box_name")}
            />
          </div>

          <div className="form-group">
            <label>{t("branch")}</label>

            <select
              value={branch}
              onChange={(e) => setBranch(e.target.value)}
            >
              <option value="">
                {t("select_branch")}
              </option>

              {branches.map((branch) => (
                <option
                  key={branch.id}
                  value={branch.id}
                >
                  {branch.name}
                </option>
              ))}
            </select>
          </div>

        </div>


      </div> */}

      <div className="card table-wrapper">
        {loading ? (
          <p>{t("loading")}</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>{t("cash_box_name")}</th>
                <th>{t("branch")}</th>
                <th>{t("actions")}</th>
              </tr>
            </thead>

            <tbody>
              {cashBoxes.map((box) => {
                const selectedBranch =
                  branches.find(
                    (branch) =>
                      Number(branch.id) ===
                      Number(box.branch)
                  );

                return (
                  <tr key={box.id}>
                    <td>{box.name}</td>

                    <td>
                      {selectedBranch?.name || "-"}
                    </td>

                   <td style={{ textAlign: "center" }}>
  <div
    style={{
      display: "flex",
      justifyContent: "center",
      alignItems: "center",
      gap: "8px",
    }}
  >
    <button
      type="button"
      className="edit-btn"
      onClick={() => handleEditCashBox(box)}
    >
      {t("edit")}
    </button>

    <button
      type="button"
      className="edit-btn"
      onClick={() => handleViewTransactions(box)}
    >
      {t("view_transactions")}
    </button>
  </div>
</td>
                  </tr>

                );
              })}
            </tbody>
          </table>
        )}
      </div>
      {selectedCashBox && (
  <div
    className="modal-overlay cash-transactions-overlay"
    onClick={() => setSelectedCashBox(null)}
  >
    <div
      className="cash-transactions-modal"
      role="dialog"
      aria-modal="true"
      aria-labelledby="cash-transactions-title"
      onClick={(e) => e.stopPropagation()}
    >
      <button
        type="button"
        className="cash-transactions-close"
        aria-label={i18n.language.startsWith("ar") ? "إغلاق" : "Close"}
        onClick={() => setSelectedCashBox(null)}
      >
        ×
      </button>

      <div className="cash-modal-header">
  <h2 id="cash-transactions-title">
    {t("cash_box_transactions")}
  </h2>
</div>

<div className="cash-modal-summary">
  <div className="cash-summary-item">
    <span>{t("cash_box_name")}</span>
    <strong>{selectedCashBox.name}</strong>
  </div>

  <div className="cash-summary-item">
    <span>{t("branch")}</span>
    <strong>
      {branches.find(
        (b) => Number(b.id) === Number(selectedCashBox.branch)
      )?.name || "-"}
    </strong>
  </div>

  <div className="cash-summary-item cash-summary-balance">
    <span>{t("current_balance")}</span>
    <strong dir="ltr">
      {transactionsLoading
        ? "..."
        : `$${transactions.reduce((total, transaction) => {
            const amount = Number(transaction.amount || 0);
            return transaction.transaction_type === "in"
              ? total + amount
              : total - amount;
          }, 0).toFixed(2)}`}
    </strong>
  </div>
</div>
    {transactionsLoading ? (
      <p>{t("loading")}</p>
    ) : transactions.length === 0 ? (
      <p>{t("no_transactions")}</p>
    ) : (
      <table>
        <thead>
          <tr>
            <th>{t("date")}</th>
            <th>{t("type")}</th>
            <th>{t("description")}</th>
            <th>{t("amount")}</th>
          </tr>
        </thead>

        <tbody>
          {transactions.map((transaction) => (
            <tr key={transaction.id}>
              <td>
                {new Date(
                  transaction.created_at
                ).toLocaleString("en-GB")}
              </td>

             <td
  style={{
    color:
      transaction.transaction_type === "in"
        ? "#16a34a"
        : "#dc2626",
    fontWeight: 600,
    whiteSpace: "nowrap",
  }}
>
  {transaction.transaction_type === "in" ? "+" : "-"}
  ${Number(transaction.amount).toFixed(2)}
</td>

        <td
  onClick={() => {
    const description = transaction.description;

    if (
      description?.startsWith("purchase_payment:") ||
      description?.startsWith("sales_payment:") ||
      description?.startsWith("cash_sale:") ||
      description?.startsWith("Cash sale - Invoice ") ||
      description?.startsWith("Cash purchase - Invoice") ||
      description?.startsWith("Sales return refund #") ||
      description?.startsWith("Purchase return refund #") ||
      description?.startsWith("expense:") ||
      description?.startsWith("Expense #")
    ) {
      handleTransactionClick(description);
    }
  }}
  style={
    transaction.description?.startsWith("purchase_payment:") ||
    transaction.description?.startsWith("sales_payment:") ||
    transaction.description?.startsWith("cash_sale:") ||
    transaction.description?.startsWith("Cash sale - Invoice ") ||
    transaction.description?.startsWith("Cash purchase - Invoice") ||
    transaction.description?.startsWith("Sales return refund #") ||
    transaction.description?.startsWith("Purchase return refund #") ||
    transaction.description?.startsWith("expense:") ||
    transaction.description?.startsWith("Expense #")
      ? {
          cursor: "pointer",
          color: "#078b9a",
          textDecoration: "underline",
          fontWeight: "600",
        }
      : {}
  }
>
  {getTransactionDescription(transaction.description)}
</td>

              <td>
  <span
    className={
      transaction.transaction_type === "in"
        ? "cash-type-in"
        : "cash-type-out"
    }
  >
    {transaction.transaction_type === "in"
      ? t("money_in")
      : t("money_out")}
  </span>
</td>
            </tr>
          ))}
        </tbody>
            </table>
    )}
    </div>
  </div>
)}
{editingCashBox && (
  <div className="modal-overlay">
    <div className="damage-modal">
      <h2>{t("edit_cash_box")}</h2>

      <label>{t("cash_box_name")}</label>
      <input
        type="text"
        value={editName}
        onChange={(e) => setEditName(e.target.value)}
      />

      <label>{t("branch")}</label>
      <select
        value={editBranch}
        onChange={(e) => setEditBranch(e.target.value)}
      >
        <option value="">{t("select_branch")}</option>

        {branches.map((branch) => (
          <option key={branch.id} value={branch.id}>
            {branch.name}
          </option>
        ))}
      </select>

      <div className="form-actions">
        <button
          type="button"
          className="save-btn"
          onClick={handleUpdateCashBox}
        >
          {t("save_changes")}
        </button>

        <button
          type="button"
          className="cancel-btn"
          onClick={() => setEditingCashBox(null)}
        >
          {t("cancel")}
        </button>
      </div>
    </div>
  </div>
)}
{showCreateModal && (
  <div className="modal-overlay">
    <div className="damage-modal">
      <h2>{t("create_cash_box")}</h2>

      <label>{t("cash_box_name")}</label>
      <input
        type="text"
        value={name}
        onChange={(e) => setName(e.target.value)}
      />

      <label>{t("branch")}</label>
      <select
        value={branch}
        onChange={(e) => setBranch(e.target.value)}
      >
        <option value="">{t("select_branch")}</option>

        {branches.map((branchItem) => (
          <option key={branchItem.id} value={branchItem.id}>
            {branchItem.name}
          </option>
        ))}
      </select>

      <div className="form-actions">
        <button
          type="button"
          className="save-btn"
          onClick={handleCreate}
        >
          {t("create")}
        </button>

        <button
          type="button"
          className="cancel-btn"
          onClick={() => {
            setShowCreateModal(false);
            setName("");
            setBranch("");
          }}
        >
          {t("cancel")}
        </button>
      </div>
    </div>
  </div>
)}
    </>
  );
}

export default CashBoxesPage;