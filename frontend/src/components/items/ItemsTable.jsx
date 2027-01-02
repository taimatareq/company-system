import { useState } from "react";
import { FaEdit, FaTrash } from "react-icons/fa";
import { useTranslation } from "react-i18next";
import Barcode from "react-barcode";
import AlertModal from "../common/AlertModal.jsx";

function ItemsTable({ items, onDelete, onEdit, canManageItems = false }) {
  const { t } = useTranslation();
  const [barcodeItem, setBarcodeItem] = useState(null);
  const [alertMessage, setAlertMessage] = useState("");
  const printBarcode = () => {
  const printContents =
    document.querySelector(".barcode-print-area").innerHTML;

  const printWindow = window.open("", "", "width=800,height=700");

  printWindow.document.write(`
    <html>
      <head>
        <title>Barcode</title>
        <style>
          body {
            margin: 0;
            padding: 20px;
            text-align: center;
            font-family: Arial, sans-serif;
          }

          button {
            display: none;
          }
        </style>
      </head>
      <body>
        ${printContents}
      </body>
    </html>
  `);

  printWindow.document.close();

  printWindow.focus();

  setTimeout(() => {
    printWindow.print();
    printWindow.close();
  }, 500);
};

  if (items.length === 0) {
    return (
      <div className="empty-state">
        <div className="empty-icon">📦</div>
        <h3>{t("no_items_found")}</h3>
        <p>{t("try_changing_filters")}</p>
      </div>
    );
  }

  return (
    <>
      <table>
        <thead>
          <tr>
            {/* <th>ID</th> */}
            <th>{t("item_name_ar")}</th>
            <th>{t("item_name_en")}</th>
            <th>{t("item_type")}</th>
            <th>{t("retail_price")}</th>
            <th>{t("retail_tax")}</th>
            <th>{t("wholesale_price")}</th>
            <th>{t("wholesale_tax")}</th>
            <th>{t("action")}</th>
          </tr>
        </thead>

        <tbody>
          {items.map((item) => (
            <tr key={item.id}>
              {/* <td>{item.id}</td> */}
              <td>{item.name}</td>
              <td dir="ltr">{item.name_en || "-"}</td>

              <td>
                {item.item_type === "service"
                  ? t("service")
                  : t("product")}
              </td>

              <td>${Number(item.retail_price || 0).toFixed(2)}</td>
              <td>{Number(item.retail_tax_rate || 0).toFixed(2)}%</td>
              <td>${Number(item.wholesale_price || 0).toFixed(2)}</td>
              <td>{Number(item.wholesale_tax_rate || 0).toFixed(2)}%</td>

              <td>
                <div className="actions-group">
                  {canManageItems && (
                    <>
                  <button
                    className="edit-btn"
                    onClick={() => onEdit(item)}
                    title={t("edit")}
                  >
                    <FaEdit />
                  </button>

                  <button
                    className="delete-btn"
                    onClick={() => onDelete(item.id)}
                    title={t("delete")}
                  >
                    <FaTrash />
                  </button>
                    </>
                  )}

                  <button
                    className="secondary-btn"
                    onClick={() => {
                          if (!item.barcode) {
                            setAlertMessage(t("item_has_no_barcode"));
                            return;
                          }

                          setBarcodeItem(item);
                        }}
                  >
                    {t("print_barcode")}
                  </button>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      {barcodeItem && (
  <div className="modal-overlay">
    <div className="modal-content barcode-print-area">
      <h3>{barcodeItem.name}</h3>

      <Barcode
  value={barcodeItem.barcode}
  width={3}
  height={90}
  fontSize={18}
  margin={10}
/>

<p>
  {barcodeItem.barcode}
</p>

            <div className="modal-actions no-print">
              <button
                className="modal-btn secondary"
                onClick={() => setBarcodeItem(null)}
              >
                {t("cancel")}
              </button>

              <button
                className="modal-btn primary"
                onClick={printBarcode}
              >
                {t("print")}
              </button>
            </div>
          </div>
        </div>
      )}
      <AlertModal
  isOpen={!!alertMessage}
  title={t("warning")}
  message={alertMessage}
  onClose={() => setAlertMessage("")}
/>
    </>
    
  );
}

export default ItemsTable;