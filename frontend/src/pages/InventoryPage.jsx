import { useEffect, useState } from "react";
import { apiFetch } from "../api";
import { useTranslation } from "react-i18next";
import DamageModal from "../components/DamageModal";
function InventoryPage() {
  const { t, i18n } = useTranslation();
  const [inventory, setInventory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [warehouseList, setWarehouseList] = useState([]);
  const [search, setSearch] = useState("");

  const [showBalanceModal, setShowBalanceModal] = useState(false);
  const [balanceWarehouse, setBalanceWarehouse] = useState("all");
  const [balanceItem, setBalanceItem] = useState("all");
  const [balanceResult, setBalanceResult] = useState(null);
  const [balanceTable, setBalanceTable] = useState([]);
  const [balanceEmpty, setBalanceEmpty] = useState(false);
  const [showDamageModal, setShowDamageModal] = useState(false);
  const [damageWarehouse, setDamageWarehouse] = useState("");
  const [damageItem, setDamageItem] = useState("");
  const [damageQuantity, setDamageQuantity] = useState("");
  const [damageNotes, setDamageNotes] = useState("");
  const [damageError, setDamageError] = useState("");
  const [damageSuccess, setDamageSuccess] = useState(false);
  const [currentPage, setCurrentPage] = useState(1);
  const [selectedWarehouse, setSelectedWarehouse] = useState("all");
  const [selectedOperation, setSelectedOperation] = useState("all");

  const itemsPerPage = 5;
  const isArabic = i18n.language?.startsWith("ar");

  const getOperationLabel = (operationType) => {
  return t(operationType);
};
  const loadInventory = async () => {
    try {
      const response = await apiFetch("/inventory/");
      const data = await response.json();

      console.log("INVENTORY DATA:", data);

      const inventoryList = Array.isArray(data)
        ? data
        : data.results || [];

      inventoryList.sort((a, b) => b.id - a.id);
      setInventory(inventoryList);
    } catch (error) {
      console.error(error);
      setInventory([]);
    } finally {
      setLoading(false);
    }
  };

  const loadWarehouses = async () => {
  try {
    const response = await apiFetch("/warehouses/");

    if (!response.ok) {
      throw new Error("Failed to load warehouses");
    }

    const data = await response.json();

    setWarehouseList(
      Array.isArray(data) ? data : data.results || []
    );
  } catch (error) {
    console.error("WAREHOUSES LOAD ERROR:", error);
  }
};

useEffect(() => {
  loadInventory();
  loadWarehouses();
}, []);

  const filteredInventory = inventory.filter((row) => {
  const searchValue = search.toLowerCase();

  return (
    row.item_name?.toLowerCase().includes(searchValue) ||
    row.warehouse_name?.toLowerCase().includes(searchValue) ||
    row.operation_type?.toLowerCase().includes(searchValue) ||
    getOperationLabel(row.operation_type)
      ?.toLowerCase()
      .includes(searchValue)
  );
});
  const warehouses = [
    "all",
    ...warehouseList.map((warehouse) => String(warehouse.id)),
  ];

  const operations = [
    "all",
    ...new Set(inventory.map((row) => row.operation_type)),
  ];

  const warehouseFilteredInventory =
    selectedWarehouse === "all"
      ? filteredInventory
      : filteredInventory.filter(
          (row) => String(row.warehouse) === selectedWarehouse
        );

  const operationFilteredInventory =
    selectedOperation === "all"
      ? warehouseFilteredInventory
      : warehouseFilteredInventory.filter(
          (row) => row.operation_type === selectedOperation
        );

  const totalPages =
    Math.ceil(operationFilteredInventory.length / itemsPerPage) || 1;

  const startIndex = (currentPage - 1) * itemsPerPage;
  const endIndex = startIndex + itemsPerPage;

  const currentInventory = operationFilteredInventory.slice(
    startIndex,
    endIndex
  );

  const handleCheckBalance = () => {
    apiFetch(
      `/inventory/item-stock/?warehouse=${balanceWarehouse}&item=${balanceItem}`
    )
      .then((res) => res.json())
      .then((data) => {
        console.log("BALANCE DATA:", data);

        if (Array.isArray(data)) {
          setBalanceTable(data);
          setBalanceResult(null);
          setBalanceEmpty(data.length === 0);
        } else {
          setBalanceResult(data);
          setBalanceTable([]);
          setBalanceEmpty(false);
        }
      })
      .catch((err) => {
        console.error(err);
      });
  };

  const handleCreateDamage = async () => {
    setDamageError("");

    if (!damageWarehouse || !damageItem || !damageQuantity) {
      setDamageError("يرجى اختيار المستودع والمادة وإدخال الكمية");
      return;
    }

    const quantity = Number(damageQuantity);

    if (!Number.isFinite(quantity) || quantity <= 0) {
      setDamageError(t("damage_quantity_must_be_positive"));
      return;
    }

    const selectedStock = inventory.find(
      (row) =>
        String(row.warehouse) === String(damageWarehouse) &&
        String(row.item) === String(damageItem)
    );

    const availableStock = Number(selectedStock?.quantity ?? 0);

    if (quantity > availableStock) {
      setDamageError(
        t("damage_insufficient_stock", {
          available: availableStock
        })
      );
      return;
    }

    try {
      const response = await apiFetch("/damages/", {
        method: "POST",
        body: JSON.stringify({
          warehouse: Number(damageWarehouse),
          damage_date: new Date().toISOString(),
          notes: damageNotes,
          items: [
            {
              item: Number(damageItem),
              quantity,
            },
          ],
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        console.error("DAMAGE ERROR:", data);

        const stockMatch = String(data?.stock || "").match(
          /Available:\s*([\d.]+)/
        );

        if (stockMatch) {
          setDamageError(
            t("damage_insufficient_stock", {
              available: Number(stockMatch[1])
            })
          );
        } else if (data?.quantity) {
          setDamageError(t("damage_quantity_must_be_positive"));
        } else {
          const errorMessage =
            data?.item ||
            data?.warehouse ||
            data?.detail ||
            data?.stock;

          setDamageError(
            Array.isArray(errorMessage)
              ? errorMessage.join(" ")
              : typeof errorMessage === "string"
                ? errorMessage
                : t("damage_create_failed")
          );
        }
        return;
      }

      await loadInventory();

      setShowDamageModal(false);
      setDamageWarehouse("");
      setDamageItem("");
      setDamageQuantity("");
      setDamageNotes("");
      setDamageError("");
      setCurrentPage(1);

      setDamageSuccess(true);
    } catch (error) {
      console.error(error);
      setDamageError(t("damage_create_failed"));
    }
  };

  const selectedDamageStock = inventory.find(
    (row) =>
      String(row.warehouse) === String(damageWarehouse) &&
      String(row.item) === String(damageItem)
  );

  return (
    <>
      <div className="page-header">
        <div>
          <h1 className="page-title">{t("inventory")}</h1>
          <p className="page-subtitle">{t("manage_stock_movements")}</p>
        </div>

        <div style={{ display: "flex", gap: "10px" }}>
          <button
            className="add-btn"
            onClick={() => {
              setDamageError("");
              setShowDamageModal(true);
            }}
          >
            تسجيل تالف
          </button>

          <button
            className="add-btn"
            onClick={() => setShowBalanceModal(true)}
          >
            {t("check_balance")}
          </button>
        </div>
      </div>

      <div
  className="dashboard-grid"
  style={{
    gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
    marginBottom: "24px",
  }}
>
  <div className="dashboard-card">
    <h3>{t("total_movements")}</h3>
    <strong>{inventory.length}</strong>
  </div>

  <div className="dashboard-card">
    <h3>{t("purchases")}</h3>
    <strong>
      {inventory.filter((i) => i.operation_type === "purchase").length}
    </strong>
  </div>

  <div className="dashboard-card">
    <h3>{t("sales")}</h3>
    <strong>
      {inventory.filter((i) => i.operation_type === "sale").length}
    </strong>
  </div>

  <div className="dashboard-card">
    <h3>{t("damages")}</h3>
    <strong>
      {inventory.filter((i) => i.operation_type === "damage").length}
    </strong>
  </div>
</div>

      <div className="table-header">
        <div className="search-box">
          <input
            type="text"
            placeholder={t("search_inventory")}
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setCurrentPage(1);
            }}
          />
        </div>

        <div className="filter-buttons">
          {warehouses.map((warehouse) => (
            <button
              key={warehouse}
              className={
                selectedWarehouse === warehouse
                  ? "filter-btn active"
                  : "filter-btn"
              }
              onClick={() => {
                setSelectedWarehouse(warehouse);
                setCurrentPage(1);
              }}
            >
              {warehouse === "all"
  ? t("all_warehouses")
  : warehouseList.find(
      (row) => String(row.id) === warehouse
    )?.name || warehouse}
            </button>
          ))}
        </div>

        <div className="filter-buttons">
          {operations.map((operation) => (
            <button
              key={operation}
              className={
                selectedOperation === operation
                  ? "filter-btn active"
                  : "filter-btn"
              }
              onClick={() => {
                setSelectedOperation(operation);
                setCurrentPage(1);
              }}
            >
              {operation === "all"
  ? t("all_operations")
  : getOperationLabel(operation)}
            </button>
          ))}
        </div>
      </div>

      <div className="card table-wrapper">
        {loading ? (
          <p>{t("loading_inventory")}</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>{t("warehouse")}</th>
                <th>{t("item")}</th>
                <th>{t("movement_qty")}</th>
                <th>{t("quantity")}</th>
                <th>{t("operation_type")}</th>
                <th>{t("operation_date")}</th>
              </tr>
            </thead>

            <tbody>
              {currentInventory.map((row) => (
                <tr key={row.id}>
                  <td>{row.id}</td>
                  <td>{row.warehouse_name}</td>
                  <td>{row.item_name}</td>
                  <td>
  <span dir="ltr" style={{ display: "inline-block" }}>
    {row.movement_qty}
  </span>
</td>
                  <td>{row.quantity}</td>
                  <td>{getOperationLabel(row.operation_type)}</td>
                  <td>
                    {row.operation_date
                      ? new Date(row.operation_date).toLocaleDateString("en-GB")
                      : "-"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}

        <div className="pagination">
          <button
            onClick={() => setCurrentPage((page) => page - 1)}
            disabled={currentPage === 1}
          >
            {t("previous")}
          </button>

          <span>
            {t("page")} {currentPage} {t("of")} {totalPages}
          </span>

          <button
            onClick={() => setCurrentPage((page) => page + 1)}
            disabled={currentPage === totalPages}
          >
            {t("next")}
          </button>
        </div>
      </div>

  {showDamageModal && (
  <DamageModal
    inventory={inventory}
    damageWarehouse={damageWarehouse}
    setDamageWarehouse={setDamageWarehouse}
    damageItem={damageItem}
    setDamageItem={setDamageItem}
    damageQuantity={damageQuantity}
    setDamageQuantity={setDamageQuantity}
    damageNotes={damageNotes}
    setDamageNotes={setDamageNotes}
    damageError={damageError}
    setDamageError={setDamageError}
    selectedDamageStock={selectedDamageStock}
    handleCreateDamage={handleCreateDamage}
    onClose={() => {
      setShowDamageModal(false);
      setDamageWarehouse("");
      setDamageItem("");
      setDamageQuantity("");
      setDamageNotes("");
      setDamageError("");
    }}
  />
)}
      {damageSuccess && (
  <div className="modal-overlay">
    <div className="modal-content delete-confirm-modal">
      <div
        className="delete-modal-icon"
        style={{
          background: "#eaf7f7",
          color: "#087f8c",
          border: "2px solid #087f8c"
        }}
      >
        ✓
      </div>

      <h3>
        {isArabic
          ? "تم تسجيل التالف وخصمه من المخزون بنجاح"
          : "Damage recorded and deducted from stock successfully"}
      </h3>

      <div className="form-actions">
        <button
          className="save-btn"
          onClick={() => setDamageSuccess(false)}
        >
          {t("ok")}
        </button>
      </div>
    </div>
  </div>
)}
      {showBalanceModal && (
        <div className="modal-overlay">
          <div
  className="balance-modal"
  style={{
    height: "auto",
    maxHeight: "90vh",
    overflowY: "auto",
    boxSizing: "border-box"
  }}
>
            <h2>{t("check_balance")}</h2>

            <select
              value={balanceWarehouse}
              onChange={(e) => {
  setBalanceWarehouse(e.target.value);
  setBalanceResult(null);
  setBalanceTable([]);
  setBalanceEmpty(false);

}}
            >
              <option value="all">{t("all_warehouses")}</option>

              {warehouseList.map((warehouse) => (
  <option key={warehouse.id} value={warehouse.id}>
    {warehouse.name}
  </option>
))}
            </select>

          <select
  value={balanceItem}
  onChange={(e) => {
    setBalanceItem(e.target.value);
    setBalanceResult(null);
    setBalanceTable([]);
    setBalanceEmpty(false);

  }}
>
  <option value="all">{t("all_items")}</option>

  {[
    ...new Map(
      inventory.map((row) => [row.item, row])
    ).values(),
  ].map((row) => (
    <option key={row.item} value={row.item}>
      {row.item_name}
    </option>
  ))}
</select>

            <button className="save-btn" onClick={handleCheckBalance}>
              {t("show_balance")}
            </button>

            {balanceResult && (
              <div className="balance-summary">
                <div className="balance-main-card">
                  <small>{t("current_quantity")}</small>
                  <h1>{balanceResult.stock}</h1>
                </div>

                <div className="balance-info-grid">
                  <div className="balance-info-card">
                    <small>{t("last_movement")}</small>
                    <h3>
                     {balanceResult.last_operation_type
  ? getOperationLabel(balanceResult.last_operation_type)
  : "-"}
                    </h3>
                  </div>

                  <div className="balance-info-card">
                    <small>{t("movement_qty")}</small>
                    <h3>
  <span dir="ltr" style={{ display: "inline-block" }}>
    {balanceResult.last_movement_qty}
  </span>
</h3>
                  </div>

                  <div className="balance-info-card">
                    <small>{t("last_date")}</small>
                    <h3>
                      {balanceResult.last_operation_date
                        ? new Date(
                            balanceResult.last_operation_date
                          ).toLocaleDateString("en-GB")
                        : "-"}
                    </h3>
                  </div>

                  <div className="balance-info-card">
                    <small>{t("total_movements")}</small>
                    <h3>{balanceResult.total_movements}</h3>
                  </div>
                </div>
              </div>
            )}
{balanceEmpty && (
  <div
    style={{
      padding: "16px",
      background: "#f4f6f8",
      borderRadius: "12px",
      textAlign: "center",
      marginTop: "16px",
      marginBottom: "16px",
      color: "#64748b"
    }}
  >
    {isArabic
      ? "لا توجد حركات مخزون حسب الاختيارات المحددة."
      : "No stock movements found for the selected filters."}
  </div>
)}
            {balanceTable.length > 0 && (
              <div
  className="balance-table-wrapper"
  style={{
    maxHeight: "55vh",
    overflowY: "auto"
  }}
>
                <table className="balance-table">
                  <thead>
                    <tr>
                      {balanceWarehouse === "all" && (
  <th>{t("warehouse")}</th>
)}

{balanceItem === "all" && (
  <th>{t("item")}</th>
)}
                      <th>{t("quantity")}</th>
                      <th>{t("last_date")}</th>
                    </tr>
                  </thead>

                  <tbody>
                    {balanceTable.map((row, index) => (
                      <tr key={index}>
                        {balanceWarehouse === "all" && (
  <td>{row.warehouse_name}</td>
)}

{balanceItem === "all" && (
  <td>{row.item_name}</td>
)}

                        <td>{row.quantity}</td>

                        <td>
                          {row.last_date
                            ? new Date(row.last_date).toLocaleDateString("en-GB")
                            : "-"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            <button
              className="cancel-btn"
              onClick={() => {
                setShowBalanceModal(false);
                setBalanceResult(null);
                setBalanceTable([]);
                setBalanceEmpty(false);

              }}
            >
              {t("close")}
            </button>
          </div>
        </div>
      )}
    </>
  );
}

export default InventoryPage;
