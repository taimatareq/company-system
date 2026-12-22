import notify from "../notify";
import { withSystemFonts } from "../receiptFonts";
import { useEffect, useState } from "react";
import { apiFetch } from "../api";
import { useTranslation } from "react-i18next";
import AlertModal from "../components/common/AlertModal";
import DateInput from "../components/common/DateInput";

function PurchasePaymentsPage() {
  const { t, i18n } = useTranslation();

  const selectedFromDebt =
    localStorage.getItem("selectedPurchasePaymentInvoice");

  const isLocked =
    localStorage.getItem("purchasePaymentLocked") === "true";

  const [invoices, setInvoices] = useState([]);
  const [cashBoxes, setCashBoxes] = useState([]);
  const [cashBox, setCashBox] = useState("");
  const [isSaving, setIsSaving] = useState(false);
  const [invoice, setInvoice] = useState(
    isLocked ? selectedFromDebt || "" : ""
  );

  const [amount, setAmount] = useState("");

  const [paymentDate, setPaymentDate] = useState(() => {
  const now = new Date();

  const localDate = new Date(
    now.getTime() - now.getTimezoneOffset() * 60000
  );

  return localDate.toISOString().slice(0, 16);
});

  const [notes, setNotes] = useState("");

  const [invoiceTotal, setInvoiceTotal] = useState(0);
  const [paidAmount, setPaidAmount] = useState(0);
  const [remaining, setRemaining] = useState(0);

  const [alertModal, setAlertModal] = useState({
    isOpen: false,
    title: "",
    message: "",
  });

  const [successfulPayment, setSuccessfulPayment] = useState(null);

  const showAlert = (message, title = "") => {
    setAlertModal({
      isOpen: true,
      title,
      message,
    });
  };

  useEffect(() => {
  if (!invoice) {
    setInvoiceTotal(0);
    setPaidAmount(0);
    setRemaining(0);
    return;
  }

  const selectedInvoice = invoices.find(
    (i) => Number(i.id) === Number(invoice)
  );

  if (!selectedInvoice) {
    setInvoiceTotal(0);
    setPaidAmount(0);
    setRemaining(0);
    return;
  }

  setInvoiceTotal(Number(selectedInvoice.net_total ?? 0));
  setPaidAmount(Number(selectedInvoice.net_paid ?? 0));
  setRemaining(Number(selectedInvoice.remaining ?? 0));

}, [invoice, invoices]);

  useEffect(() => {
    apiFetch("/purchase-invoices/")
      .then((res) => res.json())
      .then((data) => {
        const list = Array.isArray(data)
          ? data
          : data.results || [];

        const payableInvoices = list.filter(
          (invoice) =>
            invoice.payment_type === "credit" &&
            Number(invoice.remaining ?? 0) > 0
        );
        if (isLocked && selectedFromDebt) {
          const selectedInvoice = payableInvoices.find(
            (invoice) =>
              Number(invoice.id) ===
              Number(selectedFromDebt)
          );

          setInvoices(
            selectedInvoice ? [selectedInvoice] : []
          );

          return;
        }

        setInvoices(payableInvoices);
      })
      .catch((error) => {
        console.error(
          "Error loading purchase invoices:",
          error
        );

        setInvoices([]);
      });
  }, [isLocked, selectedFromDebt]);
useEffect(() => {
  let active = true;

  setCashBoxes([]);
  setCashBox("");

  const selectedInvoice = invoices.find(
    (i) => Number(i.id) === Number(invoice)
  );

  if (!selectedInvoice?.branch_id) {
    return;
  }

  apiFetch(
    `/cashboxes/?branch=${selectedInvoice.branch_id}`
  )
    .then((res) => {
      if (!res.ok) {
        throw new Error("Failed to load cash boxes");
      }

      return res.json();
    })
    .then((data) => {
      if (!active) return;

      const list = Array.isArray(data)
        ? data
        : data.results || [];

      const availableCashBoxes = list.filter(
        (box) =>
          box.box_type === "cash" &&
          Number(box.branch) ===
            Number(selectedInvoice.branch_id)
      );

      setCashBoxes(availableCashBoxes);

      if (availableCashBoxes.length === 1) {
        setCashBox(
          String(availableCashBoxes[0].id)
        );
      }
    })
    .catch((error) => {
      console.error("Error loading cash boxes:", error);
    });

  return () => {
    active = false;
  };
}, [invoice, invoices]);
  const handleSavePayment = async () => {
  if (isSaving || successfulPayment) {
    return;
  }

  if (
    !invoice ||
    !amount ||
    !Number.isFinite(Number(amount)) ||
    Number(amount) <= 0
  ) {
    showAlert(
      t("select_invoice_and_valid_amount")
    );
    return;
  }

  if (
    !cashBox ||
    !cashBoxes.some(
      (box) => Number(box.id) === Number(cashBox)
    )
  ) {
    showAlert(t("please_select_cash_box"));
    return;
  }

  const paymentAmount =
    Math.round(Number(amount) * 100) / 100;

  const remainingAmount =
    Math.round(Number(remaining) * 100) / 100;

  if (paymentAmount <= 0) {
    showAlert(
      t("select_invoice_and_valid_amount")
    );
    return;
  }

  if (paymentAmount > remainingAmount) {
    showAlert(
      t("payment_exceeds_remaining", {
        amount: remainingAmount.toFixed(2),
      })
    );
    return;
  }

  setIsSaving(true);

  try {
    const response = await apiFetch(
      "/purchase-payments/",
      {
        method: "POST",
        body: JSON.stringify({
          invoice: Number(invoice),
          cash_box: Number(cashBox),
          payment_date: new Date(
            paymentDate
          ).toISOString(),
          amount: paymentAmount,
          notes,
        }),
      }
    );

    if (!response.ok) {
      const error = await response.json();

      const errorMessage =
        typeof error === "string"
          ? error
          : Object.values(error || {})
              .flat()
              .join("\n");

      showAlert(
        errorMessage ||
          t("error_saving_payment")
      );

      return;
    }

    const paymentData = await response.json();

    setSuccessfulPayment(paymentData);

    showAlert(
      t("payment_saved_successfully"),
      t("success")
    );
  } catch (error) {
    console.error(
      "Error saving purchase payment:",
      error
    );

    showAlert(
      t("error_saving_payment")
    );
  } finally {
    setIsSaving(false);
  }
};

const handleAlertClose = async () => {
        setAlertModal({
      isOpen: false,
      title: "",
      message: "",
    });

    if (!successfulPayment) {
      return;
    }

 const printWindow = window.open("", "_blank");

    if (!printWindow) {
      notify.warning("يرجى السماح بفتح النوافذ المنبثقة");
      return;
    }

    try {
      const response = await apiFetch(
        `/purchase-payments/${successfulPayment.id}/receipt/?lang=${i18n.language.startsWith("ar") ? "ar" : "en"}`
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
      notify.error("تعذر عرض إيصال المشتريات");
    }

    localStorage.removeItem(
      "selectedPurchasePaymentInvoice"
    );

    localStorage.removeItem(
      "purchasePaymentLocked"
    );

    localStorage.setItem(
      "page",
      "supplier-debts"
    );

    setTimeout(() => {
      window.location.reload();
    }, 1500);
  };

  return (
    <>
      <div className="page-header">
        <div>
          <h1 className="page-title">
            {t("purchase_payments")}
          </h1>

          <p className="page-subtitle">
            {t("record_supplier_payments")}
          </p>
        </div>
      </div>

      <div className="card">
  {invoices.length === 0 ? (
    <div className="empty-state">
      <div className="empty-state-icon">✓</div>

      <h3>{t("no_supplier_debts")}</h3>

      <p>
        {t("no_supplier_debts_description")}
      </p>
    </div>
  ) : (
    <>
      <div className="form-grid">

        <div className="form-group">
          <label>{t("invoice")}</label>

          <select
            value={invoice}
            disabled={isLocked}
            onChange={(e) =>
              setInvoice(e.target.value)
            }
          >
            <option value="">
              {t("select_invoice")}
            </option>

            {invoices.map((inv) => (
              <option
                key={inv.id}
                value={inv.id}
              >
                PI-
                {String(inv.id).padStart(4, "0")}
                {" - "}
                {inv.supplier_name || inv.supplier}
                {" - $"}
                {inv.total_amount_usd}
              </option>
            ))}
          </select>
        </div>

        <div className="form-group">
          <label>{t("invoice_total")}</label>

          <input
            value={`$${Number(
              invoiceTotal || 0
            ).toFixed(2)}`}
            readOnly
          />
        </div>

        <div className="form-group">
          <label>{t("paid")}</label>

          <input
            value={`$${Number(
              paidAmount || 0
            ).toFixed(2)}`}
            readOnly
          />
        </div>

        <div className="form-group">
          <label>{t("remaining")}</label>

          <input
            value={`$${Number(
              remaining || 0
            ).toFixed(2)}`}
            readOnly
          />
        </div>

        <div className="form-group">
          <label>
            {t("new_payment_amount")}
          </label>

          <div className="payment-amount-row">
            <input
              type="number"
              min="0"
              step="0.01"
              value={amount}
              onChange={(e) =>
                setAmount(e.target.value)
              }
            />

            <button
              type="button"
              className="pay-full-btn"
              disabled={Number(remaining) <= 0}
              onClick={() =>
                setAmount(
                  Number(
                    remaining || 0
                  ).toFixed(2)
                )
              }
            >
              {t("pay_full_remaining")}
            </button>
          </div>
        </div>
<div className="form-group">
  <label>{t("cash_box")}</label>

  <select
    value={cashBox}
    disabled={!invoice || isSaving || !!successfulPayment}
    onChange={(e) =>
      setCashBox(e.target.value)
    }
  >
    <option value="">
      {t("select_cash_box")}
    </option>

    {cashBoxes.map((box) => (
      <option
        key={box.id}
        value={box.id}
      >
        {box.name}
      </option>
    ))}
  </select>
</div>
        <div className="form-group">
          <label>{t("payment_date")}</label>

          <DateInput
            type="datetime-local"
            value={paymentDate}
            onChange={(e) =>
              setPaymentDate(e.target.value)
            }
          />
        </div>

        <div className="form-group">
          <label>{t("notes")}</label>

          <input
            type="text"
            value={notes}
            onChange={(e) =>
              setNotes(e.target.value)
            }
          />
        </div>

      </div>

      <button
  className="add-btn"
  onClick={handleSavePayment}
  disabled={isSaving || !!successfulPayment}
>
  {isSaving ? "..." : t("save_payment")}
</button>
    </>
  )}
</div>

      <AlertModal
        isOpen={alertModal.isOpen}
        title={alertModal.title}
        message={alertModal.message}
        onClose={handleAlertClose}
        type={successfulPayment ? "success" : "warning"}
        // OK opens the receipt print window, which needs a real click
        requireAction={!!successfulPayment}
      />
    </>
  );
}

export default PurchasePaymentsPage;