import notify from "../notify";
import { useEffect, useState } from "react";
import { apiFetch } from "../api";
import { useTranslation } from "react-i18next";
import AlertModal from "../components/common/AlertModal.jsx";
import { formatDecimal, toDecimal } from "../numberUtils";
import DateInput from "../components/common/DateInput";
import { calculateSalesDiscount } from "../salesDiscount";
const API_URL = "http://127.0.0.1:8000/api";

function SalesPage({ setPage }) {
    const { t } = useTranslation();
    const [canOverrideSalePrice, setCanOverrideSalePrice] = useState(false);
    const [branches, setBranches] = useState([]);
    const [warehouses, setWarehouses] = useState([]);
    const [customers, setCustomers] = useState([]);
    const [salesReps, setSalesReps] = useState([]);
    const [items, setItems] = useState([]);
    const [exchangeRates, setExchangeRates] = useState([]);
    const [branch, setBranch] = useState("");
    const [warehouse, setWarehouse] = useState("");
    const [customer, setCustomer] = useState("");
    const [salesRep, setSalesRep] = useState("");
    const [paymentType, setPaymentType] = useState("cash");
    const [cashBoxes, setCashBoxes] = useState([]);
    const [cashBox, setCashBox] = useState("");
    const [exchangeRate, setExchangeRate] = useState("");
    const [dueDate, setDueDate] = useState("");
    const [discountType, setDiscountType] = useState("none");
    const [discountValue, setDiscountValue] = useState("");
    const invoiceHeaderReady =
      branch &&
      warehouse &&
      customer &&
      paymentType &&
      exchangeRate &&
      (paymentType !== "cash" || cashBox);
    const [showExchangeRateModal, setShowExchangeRateModal] =useState(false);
    const [newExchangeRate, setNewExchangeRate] =useState("");
    const [alertMessage, setAlertMessage] = useState("");
    const [newExchangeRateDate, setNewExchangeRateDate] =useState(new Date().toISOString().split("T")[0]);
    const [invoiceItems, setInvoiceItems] = useState([
  {
    item: "",
    quantity: "",
    unit_price_usd: "",
    unit_price_syp: "",
  },
]);
const [showCustomerModal, setShowCustomerModal] = useState(false);
const [newCustomerName, setNewCustomerName] = useState("");
const [showItemModal, setShowItemModal] =useState(false);
const [newItemName, setNewItemName] =useState("");
const [newItemCode, setNewItemCode] =useState("");
const [newRetailPrice, setNewRetailPrice] =useState("");
const [newWholesalePrice, setNewWholesalePrice] =useState("");
useEffect(() => {
  apiFetch("/users/me/")
    .then((res) => {
      if (!res.ok) {
        throw new Error("Failed to load user permissions");
      }
      return res.json();
    })
    .then((data) => {
      setCanOverrideSalePrice(
        data.can_override_sale_price === true
      );
    })
    .catch((error) => {
      console.error("Error loading permissions:", error);
      setCanOverrideSalePrice(false);
    });
}, []);
useEffect(() => {
  if (!warehouse) {
    setItems([]);
    return;
  }


  apiFetch(
  `/warehouse-items/?warehouse=${warehouse}`
)
    .then((res) => res.json())
    .then((data) => {
      console.log("WAREHOUSE ITEMS:", data);
      setItems(Array.isArray(data) ? data : []);
      setInvoiceItems([
        {
          item: "",
          quantity: "",
          unit_price_usd: "",
          unit_price_syp: "",
        },
      ]);
    })
    .catch((err) => console.error(err));
}, [warehouse]);
useEffect(() => {
  Promise.all([
  apiFetch("/branches/"),
  apiFetch("/customers/"),
  apiFetch("/exchange-rates/"),
  apiFetch("/sales-representatives/"),
])
    .then((responses) =>
      Promise.all(responses.map((res) => res.json()))
    )
    .then(([
      branchesData,
      customersData,
      ratesData,
      repsData,
    ]) => {
      setBranches(
        Array.isArray(branchesData)
          ? branchesData
          : branchesData?.results || []
      );

      setCustomers(
        Array.isArray(customersData)
          ? customersData
          : customersData?.results || []
      );

      const ratesList =
        Array.isArray(ratesData)
          ? ratesData
          : ratesData?.results || [];

      setExchangeRates(ratesList);

      if (ratesList.length > 0) {
        const latestRate = [...ratesList].sort(
          (a, b) =>
            new Date(b.rate_date) - new Date(a.rate_date)
        )[0];

        setExchangeRate(latestRate.id);
      }

      setSalesReps(
        Array.isArray(repsData)
          ? repsData
          : repsData?.results || []
      );
    })
    .catch((err) => {
      console.error(err);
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
    });
}, [branch]);
useEffect(() => {
  if (!branch) {
    setCashBoxes([]);
    setCashBox("");
    return;
  }

  apiFetch(`/cashboxes/?branch=${branch}`)
    .then((res) => res.json())
    .then((data) => {
      const boxes = Array.isArray(data)
        ? data
        : data?.results || [];

      // نعرض صناديق الكاش فقط
      const cashOnly = boxes.filter(
        (box) => box.box_type === "cash"
      );

      setCashBoxes(cashOnly);

      // إذا يوجد صندوق واحد فقط، اختاره تلقائياً
      if (cashOnly.length === 1) {
        setCashBox(String(cashOnly[0].id));
      } else {
        setCashBox("");
      }
    })
    .catch((err) => {
      console.error("Error loading cash boxes:", err);
      setCashBoxes([]);
      setCashBox("");
    });
}, [branch]);
const handleAddExchangeRate = async () => {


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
const handleItemChange = (index, field, value) => {
    // السماح بكميات بيع صحيحة وموجبة فقط
  if (field === "quantity" && value !== "") {
    const quantityText = String(value);

    if (!/^[0-9]+$/.test(quantityText)) {
      return;
    }

    const quantity = Number(quantityText);

    if (!Number.isSafeInteger(quantity) || quantity < 1) {
      return;
    }
  }
  if (field === "item") {
    const itemAlreadyExists = invoiceItems.some(
      (row, i) =>
        i !== index &&
        row.item === value
    );

    if (itemAlreadyExists) {
  setAlertMessage(t("item_already_added"));
  return;
}
  }

  const updatedItems = [...invoiceItems];

    updatedItems[index] = {
      ...updatedItems[index],
      [field]: value,
    };

    if (field === "item") {
    const selectedItem = items.find(
      (item) => Number(item.id) === Number(value)
    );

    updatedItems[index].unit_price_usd = formatDecimal(
      selectedItem?.retail_price || 0,
      4
    );
  }

  if (
    field === "item" ||
    field === "quantity" ||
    field === "unit_price_usd"
  ) {
    updatedItems[index].unit_price_syp = formatDecimal(
      calculateRow(updatedItems[index]).unitSyp,
      4
    );
  }

  if (field === "quantity") {
    const selectedItem = items.find(
      (item) =>
        item.id === Number(updatedItems[index].item)
    );

    const available = Number(selectedItem?.available_quantity || 0);

   if (
  selectedItem?.item_type !== "service" &&
  Number(value) > available
) {
  setAlertMessage(
    `${t("only_available_in_stock")} ${available}`
  );

  // عدم وضع كمية عشرية تلقائيًا في حقل البيع
  updatedItems[index].quantity = String(
    Math.max(0, Math.floor(available))
  );

  setInvoiceItems([...updatedItems]);
  return;
}
  }

  setInvoiceItems(updatedItems);
};

const addRow = () => {
  setInvoiceItems([
    ...invoiceItems,
    {
      item: "",
      quantity: "",
      unit_price_usd: "",
      unit_price_syp: "",
    },
  ]);
};

const removeRow = (index) => {
  setInvoiceItems(
    invoiceItems.filter((_, i) => i !== index)
  );
};
const selectedExchangeRate = exchangeRates.find(
  (rate) => String(rate.id) === String(exchangeRate)
);

const usdToSyp = toDecimal(
  selectedExchangeRate?.usd_to_syp || 0
);

const calculateRow = (row) => {
  const quantity = toDecimal(row.quantity || 0);

  const unitUsd = toDecimal(
    formatDecimal(row.unit_price_usd || 0, 4) || 0
  );

  const unitSyp = unitUsd
    .times(usdToSyp)
    .toDecimalPlaces(4);

  return {
    unitUsd,
    unitSyp,
    totalUsd: quantity.times(unitUsd),
    totalSyp: quantity.times(unitSyp),
  };
};

const totalUsd = invoiceItems.reduce(
  (total, row) => total.plus(calculateRow(row).totalUsd),
  toDecimal(0)
);

const totalSyp = invoiceItems.reduce(
  (total, row) => total.plus(calculateRow(row).totalSyp),
  toDecimal(0)
);

// Invoice discount: totals shown and sent are after discount.
const discount = calculateSalesDiscount({
  subtotalUsd: totalUsd,
  subtotalSyp: totalSyp,
  type: discountType,
  value: discountValue,
  rate: usdToSyp,
});
const handleCreateInvoice = async () => {
  if (!branch) {
  setAlertMessage(t("please_select_branch"));  return;
}

if (!warehouse) {
  setAlertMessage(t("please_select_warehouse"));
  return;
}

if (!customer) {
  setAlertMessage(t("please_select_customer"));
  return;
}
if (paymentType === "cash" && !cashBox) {
  setAlertMessage(t("please_select_cash_box"));
  return;
}
if (!exchangeRate || !usdToSyp.gt(0)) {
  setAlertMessage(t("please_select_exchange_rate"));
  return;
}
if (paymentType === "credit") {
  if (!dueDate) {
    setAlertMessage(t("please_select_due_date"));
    return;
  }

  const today = new Date();
  const todayString = [
    today.getFullYear(),
    String(today.getMonth() + 1).padStart(2, "0"),
    String(today.getDate()).padStart(2, "0"),
  ].join("-");

  if (dueDate < todayString) {
    setAlertMessage(t("due_date_cannot_be_past"));
    return;
  }
}
if (invoiceItems.length === 0) {
  setAlertMessage(t("please_add_at_least_one_item"));
  return;
}


const invalidItem = invoiceItems.find(
  (row) => !row.item
);

if (invalidItem) {
  setAlertMessage(t("please_complete_invoice_items"));
  return;
}

const invalidQuantity = invoiceItems.find(
  (row) =>
    !Number.isSafeInteger(Number(row.quantity)) ||
    Number(row.quantity) <= 0
);

if (invalidQuantity) {
  setAlertMessage(t("quantity_must_be_positive_integer")); 
   return;
}

const invalidPrice = invoiceItems.find(
  (row) =>
    !toDecimal(
      formatDecimal(row.unit_price_usd, 4) || 0
    ).gt(0)
);

if (invalidPrice) {
  setAlertMessage(t("unit_price_must_be_positive"));
  return;
}

if (discount.error) {
  setAlertMessage(t(discount.error));
  return;
}

const token = sessionStorage.getItem("access_token");



  const payload = {
    branch: Number(branch),
    warehouse: Number(warehouse),
    customer: Number(customer),

    sales_rep: salesRep
      ? Number(salesRep)
      : null,

    invoice_date: new Date().toISOString(),

    payment_type: paymentType,
    cash_box:
      paymentType === "cash"
        ? Number(cashBox)
        : null,
    due_date:
      paymentType === "credit"
        ? dueDate || null
        : null,

    status:
      paymentType === "cash"
        ? "paid"
        : "unpaid",

    exchange_rate: exchangeRate
      ? Number(exchangeRate)
      : null,

    discount_type: discountType,
    discount_value:
      discountType === "none"
        ? "0"
        : formatDecimal(discountValue, 2),

    items: invoiceItems.map((row) => ({
      item: Number(row.item),
      quantity: Number(row.quantity),
      ...(canOverrideSalePrice
        ? {
            unit_price_usd: formatDecimal(
              calculateRow(row).unitUsd,
              4
            ),
          }
        : {}),
    })),
  };

  try {

    const response = await fetch(
      `${API_URL}/sales-invoices/`,
      {
        method: "POST",

        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },

        body: JSON.stringify(payload),
      }
    );

    
if (!response.ok) {
  let errorData;

  try {
    errorData = await response.json();
  } catch {
    setAlertMessage(t("error_creating_invoice"));
    return;
  }

  console.error("Invoice creation error:", errorData);

  notify.apiError(errorData, t("error_creating_invoice"));

  return;
}


    notify.success(
      t("sales_invoice_created")
    );
    setPage("sales-invoices");

  } catch (error) {

    console.error(error);

    notify.error("Error creating invoice");
  }
};
const handleAddCustomer = async () => {

  

  try {

   const response = await apiFetch(
  "/customers/",
  {
    method: "POST",

    body: JSON.stringify({
      name: newCustomerName,
    }),
  }
);

    const data =
      await response.json();

    setCustomers((prev) => [
      {
        id: data.id,

        name:
          data.name ||
          newCustomerName,
      },

      ...prev,
    ]);

    setCustomer(data.id);

    setNewCustomerName("");

    setShowCustomerModal(false);

  } catch {

    notify.error(
      "Error adding customer"
    );
  }
};
const handleAddItem = async () => {

  

  try {

    const response = await apiFetch(
  "/items/",
  {
    method: "POST",

    body: JSON.stringify({

      name:
        newItemName,

      code:
        newItemCode,

      retail_price:
        Number(
          newRetailPrice
        ),

      wholesale_price:
        Number(
          newWholesalePrice
        ),

      retail_tax_rate: 0,

      wholesale_tax_rate: 0,

    }),
  }
);

    const data =
      await response.json();

    setItems((prev) => [
      data,
      ...prev,
    ]);

    setNewItemName("");

    setNewItemCode("");

    setNewRetailPrice("");

    setNewWholesalePrice("");

    setShowItemModal(false);

  } catch {

    notify.error(
      "Error adding item"
    );
  }
};
return(
  <>
  <div className="page-header">
    <div>
      <h1 className="page-title">
        {t("create_sales_invoice")}
      </h1>

      <p className="page-subtitle">
        {t("create_new_sales_invoice")}
      </p>
    </div>

    <button
      className="secondary-btn"
      onClick={() => setPage("sales-invoices")}
    >
      {t("back")}
    </button>
  </div>

  <div className="card">
    <div className="form-grid">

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

      <div className="form-group">
        <label>{t("warehouse")}</label>

        <select
          value={warehouse}
          onChange={(e) => setWarehouse(e.target.value)}
        >
          <option value="">
            {t("select_warehouse")}
          </option>

          {warehouses.map((warehouse) => (
            <option
              key={warehouse.id}
              value={warehouse.id}
            >
              {warehouse.name}
            </option>
          ))}
        </select>
      </div>

      <div className="form-group">
        <label>{t("payment_type")}</label>

        <select
          value={paymentType}
          onChange={(e) => setPaymentType(e.target.value)}
        >
          <option value="cash">
            {t("cash")}
          </option>

          <option value="credit">
            {t("credit")}
          </option>
        </select>

        {paymentType === "credit" && (
          <div className="form-group">
            <label>{t("due_date")}</label>

            <DateInput
              type="date"
              value={dueDate}
              onChange={(e) =>
                setDueDate(e.target.value)
              }
            />
          </div>
        )}
      </div>
        {paymentType === "cash" && (
  <div className="form-group">
    <label>{t("cash_box")}</label>

    <select
      value={cashBox}
      onChange={(e) => setCashBox(e.target.value)}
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
)}
      <div className="form-group">
        <label>{t("sales_representative")}</label>

        <select
          value={salesRep}
          onChange={(e) => setSalesRep(e.target.value)}
        >
          <option value="">
            {t("select_sales_representative")}
          </option>

          {salesReps.map((rep) => (
            <option
              key={rep.id}
              value={rep.id}
            >
              {rep.name}
            </option>
          ))}
        </select>
      </div>

      <div className="form-group">
        <label>{t("customer")}</label>

        <div className="exchange-rate-row">
          <select
            value={customer}
            onChange={(e) =>
              setCustomer(e.target.value)
            }
          >
            <option value="">
              {t("select_customer")}
            </option>

            {customers.map((customer) => (
              <option
                key={customer.id}
                value={customer.id}
              >
                {customer.name}
              </option>
            ))}
          </select>

          <button
            type="button"
            className="add-rate-btn"
            onClick={() =>
              setShowCustomerModal(true)
            }
          >
            +
          </button>
        </div>
      </div>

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
          <th>{t("unit_usd")}</th>
          <th>{t("unit_syp")}</th>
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
  onKeyDown={async (e) => {
    if (e.key !== "Enter") return;

    e.preventDefault();

    
    const input = e.currentTarget;
    const barcode = e.currentTarget.value.trim();

    if (!barcode) return;

    try {
      const response = await apiFetch(
        `/items/by-barcode/?barcode=${encodeURIComponent(barcode)}`
      );

      const data = await response.json();

      if (!response.ok || !data.exists || !data.item) {
        setAlertMessage(t("item_not_found"));
        input.value = "";
        return;
      }

      const scannedItem = data.item;

      console.log("SCANNED ITEM:", scannedItem);
      console.log("WAREHOUSE ITEMS:", items);


      const warehouseItem = items.find(
      (item) =>
          Number(item.id) === Number(scannedItem.id)
      );

if (!warehouseItem) {
  setAlertMessage(t("item_not_found"));
  input.value = "";
  return;
}

setInvoiceItems((prevItems) => {
  const existingIndex = prevItems.findIndex(
    (row) =>
      Number(row.item) === Number(scannedItem.id)
  );

  // المادة موجودة مسبقًا → زيد نفس البند
  if (existingIndex !== -1) {
    const updated = [...prevItems];

    const currentQuantity =
      Number(updated[existingIndex].quantity || 0);

    const newQuantity = currentQuantity + 1;

    const available =
      Number(warehouseItem.available_quantity || 0);

    if (
      warehouseItem.item_type !== "service" &&
      newQuantity > available
    ) {
      notify.warning(
        `${t("only_available_in_stock")} ${available}`
      );

      return prevItems;
    }

    updated[existingIndex] = {
      ...updated[existingIndex],
      quantity: String(newQuantity),
    };

    return updated;
  }

  // أول مرة تنعمل Scan للمادة
  const usdPrice = formatDecimal(
    warehouseItem.retail_price || 0,
    4
  );

  const newRow = {
    item: String(scannedItem.id),
    quantity: "1",
    unit_price_usd: usdPrice,
    unit_price_syp: formatDecimal(
      toDecimal(usdPrice || 0).times(usdToSyp),
      4
    ),
  };

  // إذا السطر الحالي فارغ، استخدمه
  const emptyIndex = prevItems.findIndex(
    (row) => !row.item
  );

  if (emptyIndex !== -1) {
    const updated = [...prevItems];

    updated[emptyIndex] = newRow;

    return updated;
  }

  // وإلا أضف سطرًا جديدًا
  return [...prevItems, newRow];
});

input.value = "";
      
    } catch (error) {
      console.error("Barcode scan error:", error);
      notify.warning(t("item_not_found"));
    }
  }}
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
                      {item.name}
                      ({item.available_quantity})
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

    // منع الكسور والحروف والأعداد السالبة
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
    type="text"
    inputMode="decimal"
    
    value={row.unit_price_usd}
    readOnly={!canOverrideSalePrice}
    onBlur={(e) => {
    if (!canOverrideSalePrice) return;

    handleItemChange(
      index,
      "unit_price_usd",
      formatDecimal(e.target.value, 4)
    );
  }}
    onChange={(e) => {
  if (!canOverrideSalePrice) return;

  const value = e.target.value;

  if (/^\d*(\.\d*)?$/.test(value)) {
    handleItemChange(index, "unit_price_usd", value);
  }
}}  
    style={{
      backgroundColor: canOverrideSalePrice ? "" : "#f3f4f6",
      cursor: canOverrideSalePrice ? "text" : "not-allowed",
    }}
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
                ✕
              </button>
            </td>
          </tr>
        ))}
      </tbody>

    </table>

    <button
  className="add-btn"
  disabled={!invoiceHeaderReady}
  onClick={addRow}
>
  {t("add_item")}
</button>
  </div>
<div>
  <div className="card table-wrapper">

    <div className="sales-discount-row">
      <span>{t("subtotal_before_discount")}</span>

      <strong dir="ltr">
        ${discount.subtotalUsd.toFixed(2)} / {discount.subtotalSyp.toFixed(2)} SYP
      </strong>
    </div>

    <div className="sales-discount-row sales-discount-inputs">
      <label htmlFor="sales-discount-type">{t("discount")}</label>

      <select
        id="sales-discount-type"
        value={discountType}
        onChange={(e) => {
          setDiscountType(e.target.value);
          if (e.target.value === "none") setDiscountValue("");
        }}
      >
        <option value="none">{t("discount_type_none")}</option>
        <option value="amount">{t("discount_type_amount")}</option>
        <option value="percent">{t("discount_type_percent")}</option>
      </select>

      {discountType !== "none" && (
        <input
          type="text"
          inputMode="decimal"
          dir="ltr"
          aria-label={t("discount_value")}
          placeholder={discountType === "percent" ? "%" : "$"}
          value={discountValue}
          onChange={(e) => setDiscountValue(e.target.value.trim())}
        />
      )}
    </div>

    {discountType !== "none" && (
      <div className="sales-discount-row">
        <span>{t("discount")}</span>

        {discount.error && discountValue !== "" ? (
          <span className="sales-discount-error">{t(discount.error)}</span>
        ) : (
          <strong dir="ltr">
            -${discount.discountUsd.toFixed(2)} / -{discount.discountSyp.toFixed(2)} SYP
          </strong>
        )}
      </div>
    )}

    <div className="sales-discount-row sales-discount-total">
      <span>{t("total_usd")}</span>

      <strong>
        ${discount.totalUsd.toFixed(2)}
      </strong>
    </div>

    <div className="sales-discount-row sales-discount-total">
      <span>{t("total_syp")}</span>

      <strong>
        {discount.totalSyp.toFixed(2)} SYP
      </strong>
    </div>

  </div>

  <button
    className="add-btn"
    onClick={handleCreateInvoice}
  >
    {t("create_sales_invoice")}
  </button>

</div>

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

{showCustomerModal && (
  <div className="modal-overlay">
    <div className="modal-content">

      <h3>{t("add_customer")}</h3>

      <input
        type="text"
        placeholder={t("customer_name")}
        value={newCustomerName}
        onChange={(e) =>
          setNewCustomerName(e.target.value)
        }
      />

      <div className="modal-actions">

        <button
          className="modal-btn secondary"
          onClick={() =>
            setShowCustomerModal(false)
          }
        >
          {t("cancel")}
        </button>

        <button
          className="modal-btn primary"
          onClick={handleAddCustomer}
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
        onChange={(e) =>
          setNewItemName(e.target.value)
        }
      />

      <input
        type="text"
        placeholder={t("code")}
        value={newItemCode}
        onChange={(e) =>
          setNewItemCode(e.target.value)
        }
      />

      <input
        type="number"
        placeholder={t("retail_price_usd")}
        value={newRetailPrice}
        onChange={(e) =>
          setNewRetailPrice(e.target.value)
        }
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
          onClick={() =>
            setShowItemModal(false)
          }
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
<AlertModal
  isOpen={!!alertMessage}
  title={t("warning")}
  message={alertMessage}
  onClose={() => setAlertMessage("")}
/>

</>
);
}

export default SalesPage;