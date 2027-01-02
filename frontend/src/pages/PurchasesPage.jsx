import { itemLabel } from "../itemName";
import { useEffect, useState } from "react";
import notify from "../notify";
import { apiFetch } from "../api";
import { useTranslation } from "react-i18next";
import { formatDecimal, toDecimal } from "../numberUtils";
import DateInput from "../components/common/DateInput";
const API_URL = "http://127.0.0.1:8000/api";

function PurchasesPage({ setPage }) {
  const { t } = useTranslation();
  const [branches, setBranches] = useState([]);
  const [warehouses, setWarehouses] = useState([]);
  const [suppliers, setSuppliers] = useState([]);
  const [items, setItems] = useState([]);
  const [warehouseItems, setWarehouseItems] = useState([]);
  const [stockLoaded, setStockLoaded] = useState(false);
  const [exchangeRates, setExchangeRates] = useState([]);
  const [branch, setBranch] = useState("");
  const [warehouse, setWarehouse] = useState("");
  const [supplier, setSupplier] = useState("");
  const [paymentType, setPaymentType] = useState("cash");
  const [dueDate, setDueDate] = useState("");
  const [exchangeRate, setExchangeRate] = useState("");
  const [showExchangeRateModal, setShowExchangeRateModal] =useState(false);
  const [newExchangeRate, setNewExchangeRate] =useState("");
  const [newExchangeRateDate, setNewExchangeRateDate] =useState(new Date().toISOString().split("T")[0]);
  const [invoiceItems, setInvoiceItems] = useState([{item: "",quantity: "",unit_cost_usd: "",unit_cost_syp: "",},]);
  const [showSupplierModal, setShowSupplierModal] = useState(false);
  const [newSupplierName, setNewSupplierName] = useState("");
  const [cashBoxes, setCashBoxes] = useState([]);
  const [cashBox, setCashBox] = useState("");
  const [showItemModal, setShowItemModal] = useState(false);
  const [newItemName, setNewItemName] = useState("");
  const [newItemCode, setNewItemCode] = useState("");
  const [newRetailPrice, setNewRetailPrice] = useState("");
  const [newWholesalePrice, setNewWholesalePrice] =
  useState("");
  const filteredCashBoxes = cashBoxes.filter(
  (box) =>
    String(box.branch) === String(branch) &&
    box.box_type === "cash"
  );
  const invoiceHeaderReady =
  branch &&
  warehouse &&
  supplier &&
  paymentType &&
  exchangeRate &&
  (paymentType !== "credit" || dueDate) &&
  (paymentType !== "cash" || cashBox);
  useEffect(() => {

    // const headers = {
    //   Authorization: `Bearer ${token}`,
    //   "Content-Type": "application/json",
    // };

    Promise.all([
     apiFetch("/branches/")
    .then((res) => res.json()),

    apiFetch("/suppliers/")
    .then((res) => res.json()),

    apiFetch("/items/")
    .then((res) => res.json()),

    apiFetch("/exchange-rates/")
    .then((res) => res.json()),
    apiFetch("/cashboxes/")
    .then((res) => res.json()),
        ])

      .then(([branchesData, suppliersData, itemsData, ratesData, cashBoxesData]) => {
        setCashBoxes(
        Array.isArray(cashBoxesData)
          ? cashBoxesData
          : cashBoxesData.results || []
      );
        setBranches(Array.isArray(branchesData) ? branchesData : branchesData.results || []);
        setSuppliers(Array.isArray(suppliersData) ? suppliersData : suppliersData.results || []);
        setItems(Array.isArray(itemsData) ? itemsData : itemsData.results || []);
        const ratesList =
            Array.isArray(ratesData)
              ? ratesData
              : ratesData.results || [];

          setExchangeRates(ratesList);

          if (ratesList.length > 0) {
            const latestRate = [...ratesList].sort(
              (a, b) => new Date(b.rate_date) - new Date(a.rate_date)
            )[0];

            setExchangeRate(latestRate.id);
          }
      })
      .catch((err) => {
        console.error(err);
        notify.error("Failed to load purchase data");
      });
  }, []);

  useEffect(() => {
    if (!branch) {
      setWarehouses([]);
      setWarehouse("");
      return;
    }


    apiFetch(
  `/warehouses/by-branch/?branch=${branch}`
)
      .then((res) => res.json())
      .then((data) => {
        setWarehouses(Array.isArray(data) ? data : []);
        setWarehouse("");
      })
      .catch((err) => {
        console.error(err);
        notify.error("Failed to load warehouses");
      });
  }, [branch]);
useEffect(() => {
  let active = true;

  setWarehouseItems([]);
  setStockLoaded(false);

  if (!warehouse) return;

  apiFetch(`/warehouse-items/?warehouse=${warehouse}`)
    .then((res) => {
      if (!res.ok) {
        throw new Error("Failed to load warehouse items");
      }

      return res.json();
    })
    .then((data) => {
      if (!active) return;

      setWarehouseItems(
        Array.isArray(data) ? data : data.results || []
      );

      setStockLoaded(true);
    })
    .catch((err) => {
      if (!active) return;

      console.error("Error loading warehouse items:", err);
      setWarehouseItems([]);
    });

  return () => {
    active = false;
  };
}, [warehouse]);
const getItemStock = (itemId) => {
  if (!stockLoaded) return "—";

  const warehouseItem = warehouseItems.find(
    (item) => String(item.id) === String(itemId)
  );

  return Number(warehouseItem?.available_quantity ?? 0);
};
const handleItemChange = (index, field, value) => {
    // منع الكميات الكسرية أو غير الصحيحة
  if (field === "quantity") {
    const quantityText = String(value);

    // السماح بتفريغ الحقل أثناء التعديل
    if (quantityText !== "") {
      if (!/^[0-9]+$/.test(quantityText)) {
        return;
      }

      const quantity = Number(quantityText);

      if (!Number.isSafeInteger(quantity) || quantity < 1) {
        return;
      }
    }
  }
  // إذا تم اختيار مادة
  if (field === "item") {
    const existingIndex = invoiceItems.findIndex(
      (row, i) =>
        i !== index &&
        Number(row.item) === Number(value)
    );

    // المادة موجودة مسبقًا → زيد الكمية 1
    if (existingIndex !== -1) {
      const updatedItems = [...invoiceItems];

      updatedItems[existingIndex] = {
        ...updatedItems[existingIndex],
        quantity: String(
          Math.max(
            0,
            Number.isSafeInteger(Number(updatedItems[existingIndex].quantity))
              ? Number(updatedItems[existingIndex].quantity)
              : 0
          ) + 1
        ),

      };

      setInvoiceItems(updatedItems);
      return;
    }

    // المادة غير موجودة → أضفها للسطر الحالي
    const updatedItems = [...invoiceItems];

    updatedItems[index] = {
      ...updatedItems[index],
      item: value,
      quantity: updatedItems[index].quantity || "1",
    };

    // جلب آخر سعر شراء
    apiFetch(`/items/${value}/last-purchase-price/`)
      .then((res) => res.json())
      .then((data) => {
        updatedItems[index] = {
          ...updatedItems[index],
          unit_cost_usd: formatDecimal(data.unit_cost_usd || 0),
          unit_cost_syp: formatDecimal(data.unit_cost_syp || 0),
        };

        setInvoiceItems([...updatedItems]);
      });

    return;
  }

  // تعديل الكمية أو الأسعار
  const updatedItems = [...invoiceItems];

  updatedItems[index] = {
    ...updatedItems[index],
    [field]: value,
  };

  setInvoiceItems(updatedItems);
};

 const handleBarcodeScan = async (e, index) => {
  if (e.key !== "Enter") return;

  e.preventDefault();

  const input = e.currentTarget;
  const barcode = input.value.trim();

  if (!barcode) return;

  try {
    const response = await apiFetch(
      `/items/by-barcode/?barcode=${encodeURIComponent(barcode)}`
    );

    const data = await response.json();

    if (!response.ok || !data.exists || !data.item) {
      notify.warning(t("item_not_found"));
      input.value = "";
      return;
    }

    const scannedItem = data.item;

    // جيب آخر سعر شراء
    const priceResponse = await apiFetch(
      `/items/${scannedItem.id}/last-purchase-price/`
    );

    const priceData = await priceResponse.json();

    setInvoiceItems((prevItems) => {
      // هل المادة موجودة مسبقاً؟
      const existingIndex = prevItems.findIndex(
        (row) =>
          Number(row.item) === Number(scannedItem.id)
      );

      // موجودة → زيد الكمية واحد
      if (existingIndex !== -1) {
        const updated = [...prevItems];

        const currentQuantity = Number(
          updated[existingIndex].quantity || 0
        );

        updated[existingIndex] = {
          ...updated[existingIndex],
          quantity: String(currentQuantity + 1),
        };

        return updated;
      }

      // المادة غير موجودة → أنشئ سطر جديد
      const newRow = {
        item: String(scannedItem.id),
        quantity: "1",
        unit_cost_usd: formatDecimal(priceData.unit_cost_usd || 0),
        unit_cost_syp: formatDecimal(priceData.unit_cost_syp || 0),
      };

      // إذا في سطر فارغ استخدمه
      const emptyIndex = prevItems.findIndex(
        (row) => !row.item
      );

      if (emptyIndex !== -1) {
        const updated = [...prevItems];

        updated[emptyIndex] = newRow;

        return updated;
      }

      // ما في سطر فارغ → أضف سطر
      return [...prevItems, newRow];
    });

    // فضّي مربع السكان ليكون جاهز للسكان التالي
    input.value = "";

  } catch (error) {
    console.error("Barcode scan error:", error);
    notify.warning(t("item_not_found"));
  }
};

  const addRow = () => {
    setInvoiceItems([
      ...invoiceItems,
      {
        item: "",
        quantity: "",
        unit_cost_usd: "",
        unit_cost_syp: "",
      },
    ]);
  };

  const removeRow = (index) => {
    setInvoiceItems(invoiceItems.filter((_, i) => i !== index));
  };

  const handleCreateInvoice = () => {
    if (!branch) {
  notify.warning(t("please_select_branch"));
  return;
}

if (!warehouse) {
  notify.warning(t("please_select_warehouse"));
  return;
}

if (!supplier) {
  notify.warning(t("please_select_supplier"));
  return;
}

if (!exchangeRate || !usdToSyp.gt(0)) {
    notify.warning(t("please_select_exchange_rate"));
  return;
}
if (
  paymentType === "cash" &&
  !filteredCashBoxes.some(
    (box) => String(box.id) === String(cashBox)
  )
) {
  notify.warning(t("please_select_cash_box"));
  return;
}
if (paymentType === "credit" && !dueDate) {
  notify.warning(t("please_select_due_date"));
  return;
}

if (invoiceItems.length === 0) {
  notify.warning(t("please_add_at_least_one_item"));
  return;
}

if (invoiceItems.some((row) => !row.item)) {
  notify.warning(t("please_complete_invoice_items"));
  return;
}

if (
  invoiceItems.some(
    (row) =>
      !Number.isSafeInteger(Number(row.quantity)) ||
      Number(row.quantity) <= 0
  )
) {
  notify.warning(t("quantity_must_be_positive_integer"));
  return;
}

if (
  invoiceItems.some(
    (row) => !toDecimal(formatDecimal(row.unit_cost_usd, 4) || 0).gt(0)
  )
) {
  notify.warning(t("unit_cost_must_be_positive"));
  return;
}
    if (
      paymentType === "credit" &&
      !dueDate
    ) {
      notify.warning(t("please_select_due_date"));

      return;
    }
    if (
  invoiceItems.length === 0 ||
  invoiceItems.some(
    (row) =>
      !row.item ||
      Number(row.quantity) <= 0 ||
      !toDecimal(
        formatDecimal(row.unit_cost_usd, 4) || 0
      ).gt(0)
  )
) {
  notify.warning(t("please_complete_invoice_items"));
  return;
}
    const payload = {
    branch: Number(branch),
    warehouse: Number(warehouse),
    supplier: Number(supplier),
    invoice_date: new Date().toISOString(),
    payment_type: paymentType,
    cash_box:
    paymentType === "cash"
      ? Number(cashBox)
      : null,
    due_date: paymentType === "credit" ? dueDate || null : null,
    status:
        paymentType ==="cash"
        ? "paid"
        :"unpaid",
    exchange_rate: exchangeRate ? Number(exchangeRate) : null,

    items: invoiceItems.map((row) => {
        const calculated = calculateRow(row);

        return {
        item: Number(row.item),
        quantity: Number(row.quantity),
        unit_cost_usd: formatDecimal(calculated.unitUsd, 4),
        unit_cost_syp: formatDecimal(calculated.unitSyp, 4),
        };
    }),
    };
    console.log("PURCHASE PAYLOAD:", payload);
    apiFetch("/purchase-invoices/", {
  method: "POST",

  body: JSON.stringify(payload),
})
      .then(async (res) => {
        const data = await res.json();

        if (!res.ok) {
          console.log(data);
          notify.apiError(data, t("failed_to_create_purchase_invoice"));
          return;
        }

        notify.success(t("purchase_invoice_created"));
    setPage("purchase-invoices");
      })
      .catch((err) => {
        console.error(err);
        notify.error("Error creating purchase invoice");
      });
  };
// const selectedExchangeRate = exchangeRates.find(
//   (rate) => String(rate.id) === String(exchangeRate)
// );

// const usdToSyp = Number(
//   selectedExchangeRate?.usd_to_syp || 0
// );
const selectedExchangeRate =
  exchangeRates.find(
    (rate) => String(rate.id) === String(exchangeRate)
  );

const usdToSyp = toDecimal(
  selectedExchangeRate?.usd_to_syp || 0
);

const calculateRow = (row) => {
  const quantity = toDecimal(row.quantity || 0);

  const unitUsd = toDecimal(
    formatDecimal(row.unit_cost_usd || 0, 4) || 0
  );

  const unitSyp = (
    usdToSyp.gt(0)
      ? unitUsd.times(usdToSyp)
      : toDecimal(
          formatDecimal(row.unit_cost_syp || 0, 4) || 0
        )
  ).toDecimalPlaces(4);

  return {
    unitUsd,
    unitSyp,
    totalUsd: quantity.times(unitUsd),
    totalSyp: quantity.times(unitSyp),
  };
};

const invoiceTotalUsd = invoiceItems.reduce(
  (total, row) => total.plus(calculateRow(row).totalUsd),
  toDecimal(0)
);

const invoiceTotalSyp = invoiceItems.reduce(
  (total, row) => total.plus(calculateRow(row).totalSyp),
  toDecimal(0)
);const handleAddExchangeRate = async () => {


  try {

   const response = await apiFetch(
  "/exchange-rates/",
  {
    method: "POST",

    body: JSON.stringify({
      rate_date: newExchangeRateDate,

      usd_to_syp:
        Number(newExchangeRate),
    }),
  }
);

    const data = await response.json();

    setExchangeRates([
      data,
      ...exchangeRates,
    ]);

    setExchangeRate(data.id);

    setNewExchangeRate("");

    setShowExchangeRateModal(false);

  } catch (error) {

    console.error(error);

    notify.error("Error adding exchange rate");
  }
};
const handleAddSupplier = async () => {

const response = await apiFetch(
  "/suppliers/",
  {
    method: "POST",

    body: JSON.stringify({
      name: newSupplierName,
    }),
  }
);
  const data = await response.json();

setSuppliers((prev) => [
  {
    id: data.id,
    name: data.name,
  },
  ...prev,
]);  setSupplier(data.id);
  setNewSupplierName("");
  setShowSupplierModal(false);
};
const handleAddItem = async () => {


  try {

    const response = await apiFetch(
  "/items/",
  {
    method: "POST",

    body: JSON.stringify({
      name: newItemName,

      code: newItemCode,

      retail_price:
        Number(newRetailPrice),

      wholesale_price:
        Number(newWholesalePrice),

      retail_tax_rate: 0,

      wholesale_tax_rate: 0,
    }),
  }
);

    const data = await response.json();

    setItems((prev) => [
      data,
      ...prev,
    ]);

    setNewItemName("");
    setNewItemCode("");
    setNewRetailPrice("");

    setShowItemModal(false);

  } catch (error) {

    console.error(error);

    notify.error("Error adding item");
  }
};
  return (
  <>
      <div className="page-header">
        <div>
          <h1 className="page-title">{t("purchases")}</h1>
          <p className="page-subtitle">{t("create_purchase_invoices")}</p>
        </div>
      </div>

      <div className="card">
        <div className="form-grid">
          <div className="form-group">
            <label>{t("branch")}</label>
            <select
  value={branch}
  onChange={(e) => {
    setBranch(e.target.value);
    setCashBox("");
    setWarehouse("");
  }}
>
              <option value="">{t("select_branch")}</option>
              {branches.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.name}
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
            <label>{t("warehouse")}</label>
            <select value={warehouse} onChange={(e) => setWarehouse(e.target.value)}>
              <option value="">{t("select_warehouse")}</option>
              {warehouses.map((w) => (
                <option key={w.id} value={w.id}>
                  {w.name}
                </option>
              ))}
            </select>
          </div>

          <div className="form-group">
  <label>{t("supplier")}</label>

  <div className="exchange-rate-row">
    <select
      value={supplier}
      onChange={(e) => setSupplier(e.target.value)}
    >
      <option value="">{t("select_supplier")}</option>

      {suppliers.map((s) => (
        <option key={s.id} value={s.id}>
          {s.name}
        </option>
      ))}
    </select>

    <button
      type="button"
      className="add-rate-btn"
      onClick={() => setShowSupplierModal(true)}
    >
      +
    </button>
  </div>
</div>

          <div className="form-group">
            <label>{t("payment_type")}</label>
<select
  value={paymentType}
  onChange={(e) => {
    setPaymentType(e.target.value);
    setCashBox("");
    setDueDate("");
  }}
>              <option value="cash">{t("cash")}</option>
              <option value="credit">{t("credit")}</option>
            </select>
          </div>
  {paymentType === "cash" && (
  <div className="form-group">
    <label>{t("cash_box")}</label>

    <select
      value={cashBox}
      disabled={!branch}
      onChange={(e) => setCashBox(e.target.value)}
    >
      <option value="">
        {t("select_cash_box")}
      </option>

      {filteredCashBoxes.map((box) => (
        <option key={box.id} value={box.id}>
          {box.name}
        </option>
      ))}
    </select>
  </div>
)}
          {paymentType === "credit" && (
            <div className="form-group">
              <label>{t("due_date")}</label>
              <DateInput type="date" value={dueDate} onChange={(e) => setDueDate(e.target.value)} />
            </div>
          )}

         <div className="form-group">
  <label>{t("exchange_rate")}</label>

  <div className="exchange-rate-row">

    <select
      value={exchangeRate}
      onChange={(e) =>
        setExchangeRate(e.target.value)
      }
    >
      <option value="">
        {t("select_exchange_rate")}
      </option>

      {exchangeRates.map((rate) => (
        <option
          key={rate.id}
          value={rate.id}
        >
          {rate.usd_to_syp}
        </option>
      ))}
    </select>

    <button
      type="button"
      className="add-rate-btn"
      onClick={() =>
        setShowExchangeRateModal(true)
      }
    >
      +
    </button>

  </div>
</div>
        </div>
      </div>

      <div className="card table-wrapper">
        <table>
          <thead>
            <tr>
              <th>{t("item")}</th>
              <th>{t("quantity")}</th>
              <th>{t("unit_cost_usd")}</th>
              <th>{t("unit_cost_syp")}</th>
              <th>{t("total_usd")}</th>
              <th>{t("total_syp")}</th>
              <th>{t("action")}</th>
            </tr>
          </thead>

          <tbody>
  {invoiceItems.map((row, index) => (
    <tr key={index}>
    <td>
  <div className="exchange-rate-row">

    <input
      type="text"
      placeholder={
        invoiceHeaderReady
          ? t("scan_barcode")
          : t("complete_invoice_details_first")
      }
      disabled={!invoiceHeaderReady}
      onKeyDown={(e) => handleBarcodeScan(e, index)}
      style={{
        maxWidth: "160px",
      }}
    />

    <select
      value={row.item}
      disabled={!invoiceHeaderReady}
      onChange={(e) =>
        handleItemChange(
          index,
          "item",
          e.target.value
        )
      }
    >
      <option value="">
        {t("select_item")}
      </option>

      {items.map((item) => (
  <option
    key={item.id}
    value={item.id}
  >
    {itemLabel(item)}
    {item.item_type !== "service"
      ? ` (${getItemStock(item.id)})`
      : ""}
  </option>
))}
    </select>

    <button
      type="button"
      className="add-rate-btn"
      disabled={!invoiceHeaderReady}
      onClick={() => setShowItemModal(true)}
    >
      +
    </button>

  </div>
</td>
      <td>
  <input
    type="text"
    inputMode="numeric"
    pattern="[0-9]*"
    value={row.quantity}
    onChange={(e) => {
      const value = e.target.value;

      // السماح بتفريغ الحقل لتغيير الكمية
      if (value === "") {
        handleItemChange(index, "quantity", "");
        return;
      }

      // منع الكسور والحروف والإشارات السالبة
      if (!/^[0-9]+$/.test(value)) {
        return;
      }

      const quantity = Number(value);

      // قبول الأعداد الصحيحة الموجبة فقط
      if (!Number.isSafeInteger(quantity) || quantity < 1) {
        return;
      }

      handleItemChange(index, "quantity", value);
    }}
  />
</td>

      <td>
        <input
  type="number"
  step="any"
  min="0"
  value={row.unit_cost_usd}
  onBlur={(e) =>
    handleItemChange(
      index,
      "unit_cost_usd",
      formatDecimal(e.target.value, 4)
    )
  }
          onChange={(e) =>
            handleItemChange(
              index,
              "unit_cost_usd",
              e.target.value
            )
          }
        />
      </td>

      <td>
        {/* Display-only: a text field, because Chrome/Edge show programmatic values of number fields in the Windows digit style (Arabic-Indic on some client machines). */}
        <input
          type="text"
value={formatDecimal(calculateRow(row).unitSyp, 4)}
          readOnly
          tabIndex={-1}
        />
      </td>

      <td>
        {calculateRow(row).totalUsd.toFixed(2)}
      </td>

      <td>
        {calculateRow(row).totalSyp.toFixed(2)}
      </td>

      <td>
        <button
          className="delete-btn"
          onClick={() => removeRow(index)}
        >
          X
        </button>
      </td>
    </tr>
  ))}
</tbody>
        </table>

        <button className="add-btn" onClick={addRow}  disabled={!invoiceHeaderReady}
>
          {t("add_item")}
        </button>
</div>
<div>
    <div className="card table-wrapper">
  <div>
    <span>{t("total_usd")}</span>
    <strong>
      ${invoiceTotalUsd.toFixed(2)}
    </strong>
  </div>
<br></br>
  <div>
    <span>{t("total_syp")}</span>
    <strong>
      {invoiceTotalSyp.toFixed(2)} SYP
    </strong>
  </div>
</div>
</div>
        <button className="add-btn" onClick={handleCreateInvoice}>
          {t("create_purchase_invoice")}
        </button>
      {showExchangeRateModal && (

  <div className="modal-overlay">

    <div className="modal-content">

      <h3>{t("add_exchange_rate")}</h3>

      <DateInput
        type="date"
        value={newExchangeRateDate}
        onChange={(e) =>
          setNewExchangeRateDate(e.target.value)
        }
      />

      <input
        type="number"
        placeholder={t("usd_to_syp")}
        value={newExchangeRate}
        onChange={(e) =>
          setNewExchangeRate(e.target.value)
        }
      />

      <div className="modal-actions">

        <button
          className="modal-btn secondary"
          onClick={() =>
            setShowExchangeRateModal(false)
          }
        >
          {t("cancel")}
        </button>

        <button
          className="modal-btn primary"
          onClick={handleAddExchangeRate}
        >
          {t("save")}
        </button>

      </div>

    </div>

  </div>
)}
{showSupplierModal && (
  <div className="modal-overlay">
    <div className="modal-content">
      <h3>{t("add_supplier")}</h3>

      <input
        type="text"
        placeholder={t("supplier_name")}
        value={newSupplierName}
        onChange={(e) => setNewSupplierName(e.target.value)}
      />

      <div className="modal-actions">
        <button
          className="modal-btn secondary"
          onClick={() => setShowSupplierModal(false)}
        >
          {t("cancel")}
        </button>

        <button
          className="modal-btn primary"
          onClick={handleAddSupplier}
        >
          {t("save")}
        </button>
      </div>
    </div>
  </div>
)}
{showItemModal && (
  <div className="modal-overlay">
    <div className="modal-content">
      <h3>{t("add_item")}</h3>

      <input
        type="text"
        placeholder={t("item_name")}
        value={newItemName}
        onChange={(e) => setNewItemName(e.target.value)}
      />

      <input
        type="text"
        placeholder={t("code")}
        value={newItemCode}
        onChange={(e) => setNewItemCode(e.target.value)}
      />

      <input
  type="number"
  placeholder={t("retail_price_usd")}
  value={newRetailPrice}
  onChange={(e) => setNewRetailPrice(e.target.value)}
/>

<input
  type="number"
  placeholder={t("wholesale_price_usd")}
  value={newWholesalePrice}
  onChange={(e) =>
    setNewWholesalePrice(e.target.value)
  }
/>

      <div className="modal-actions">
        <button
          className="modal-btn secondary"
          onClick={() => setShowItemModal(false)}
        >
          {t("cancel")}
        </button>

        <button
          className="modal-btn primary"
          onClick={handleAddItem}
        >
          {t("save")}
        </button>
      </div>
    </div>
  </div>
)}

        </>
  );
}

export default PurchasesPage;