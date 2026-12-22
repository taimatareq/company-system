import { useEffect, useState } from "react";
import { apiFetch } from "../api";
import { useTranslation } from "react-i18next";
import {
  FiFileText,
  FiShoppingCart,
  FiArrowDownCircle,
  FiArrowUpCircle,
} from "react-icons/fi";
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  LineChart,
  Line,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  LabelList,
  BarChart,
  Bar,
} from "recharts";

function DashboardPage() {
  const { t } = useTranslation();

  const [salesCount, setSalesCount] = useState(0);
  const [purchaseCount, setPurchaseCount] = useState(0);
  const [itemsCount, setItemsCount] = useState(0);
  const [customersCount, setCustomersCount] = useState(0);
  const [suppliersCount, setSuppliersCount] = useState(0);
  const [inventoryCount, setInventoryCount] = useState(0);

  const [inventory, setInventory] = useState([]);
  const [topSellingItems, setTopSellingItems] = useState([]);
  const [monthlySales, setMonthlySales] = useState([]);

  const [financeData, setFinanceData] = useState(null);
  const [financeLoadState, setFinanceLoadState] = useState("loading");

  useEffect(() => {
  let active = true;

  const load = async (endpoint, onSuccess, onFailure) => {
    try {
      const response = await apiFetch(endpoint);

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }

      const data = await response.json();

      if (active) onSuccess(data);
    } catch (error) {
      console.error(endpoint, error);

      if (active && onFailure) onFailure();
    }
  };

  const getList = (data) => {
    if (Array.isArray(data)) return data;
    if (Array.isArray(data?.results)) return data.results;

    throw new Error("Invalid list response");
  };

  load("/sales-invoices/", data =>
    setSalesCount(data.count ?? getList(data).length)
  );

  load("/purchase-invoices/", data =>
    setPurchaseCount(data.count ?? getList(data).length)
  );

  load("/items/", data =>
    setItemsCount(data.count ?? getList(data).length)
  );

  load("/customers/", data =>
    setCustomersCount(data.count ?? getList(data).length)
  );

  load("/suppliers/", data =>
    setSuppliersCount(data.count ?? getList(data).length)
  );

  load("/inventory/", data => {
    const list = getList(data);
    setInventory(list);
    setInventoryCount(list.length);
  });

  load("/top-selling-items/", data =>
    setTopSellingItems(getList(data))
  );

  load("/monthly-sales-trend/", data =>
    setMonthlySales(getList(data))
  );

  load(
    "/receivables-payables/",
    data => {
      const validAmount = value =>
        value !== null &&
        value !== undefined &&
        String(value).trim() !== "" &&
        Number.isFinite(Number(value));

      if (
        !validAmount(data.receivables) ||
        !validAmount(data.payables)
      ) {
        throw new Error("Invalid finance response");
      }

      setFinanceData(data);
      setFinanceLoadState("ready");
    },
    () => setFinanceLoadState("error")
  );

  return () => {
    active = false;
  };
}, []);

  const COLORS = [
  "#078B9A",
  "#42B8C4",
  "#9EDDE3",
  "#D7F0F2",
  "#F59E0B",
  "#64748B",
  "#EF4444",
  "#6366F1",
];

  const operationCounts = inventory.reduce((counts, row) => {
  const type = row.operation_type || "other";

  counts[type] = (counts[type] || 0) + 1;

  return counts;
}, {});

  const operationChartData = Object.entries(operationCounts).map(
    ([type, value]) => ({
      name: t(type, type),
      value,
    })
  );

  const topSellingChartData = (topSellingItems || []).map(
    (item) => ({
      name: item.name,
      // API sends Decimal quantities as strings; charts need numbers
      quantity: Number(item.quantity || 0),
    })
  );

  const monthlySalesChartData = (monthlySales || []).map(
    (row) => ({
      month: row.month,
      total: Number(row.total || 0),
    })
  );

  const formatMoney = (value) => {
    return Number(value || 0).toLocaleString("en-US");
  };
  const formatFinanceValue = (field) => {
  if (financeLoadState === "loading") {
    return t("loading", "Loading...");
  }

  if (financeLoadState !== "ready" || !financeData) {
    return "—";
  }

  return `$${formatMoney(financeData[field])}`;
};
const CustomItemTick = ({ x, y, payload }) => {
  const fullName = String(payload.value ?? "");
  const name =
    fullName.length > 18 ? `${fullName.slice(0, 17)}…` : fullName;
  // Arabic names are drawn right-to-left; anchor so text ends next to the bar
  const isRtlName = /[\u0600-\u06FF]/.test(name);

  return (
    <text
      x={x - 10}
      y={y}
      dy={4}
      textAnchor={isRtlName ? "start" : "end"}
      direction={isRtlName ? "rtl" : "ltr"}
      fill="#10151f"
      fontSize={12}
      fontWeight={500}
    >
      <title>{fullName}</title>
      {name}
    </text>
  );
};

const formatQuantity = (value) =>
  Number(value || 0).toLocaleString(undefined, {
    maximumFractionDigits: 2,
  });
  return (
    <div className="modern-dashboard">
      {/* HEADER */}
      <div className="dashboard-header">
        <div>
          <h1 className="page-title">{t("dashboard")}</h1>
          <p className="dashboard-subtitle">
            {t("business_overview")}
          </p>
        </div>
      </div>

      {/* MAIN KPI CARDS */}
      <div className="dashboard-kpi-grid">
        <div className="dashboard-kpi-card">
          <div className="dashboard-kpi-icon">
  <FiFileText size={22} />
</div>
          <div>
            <span className="dashboard-kpi-label">
              {t("sales_invoices")}
            </span>

            <strong className="dashboard-kpi-value">
              {salesCount}
            </strong>

            <span className="dashboard-kpi-description">
              {t("total_sales_invoices")}
            </span>
          </div>
        </div>

        <div className="dashboard-kpi-card">
<div className="dashboard-kpi-icon">
  <FiShoppingCart size={22} />
</div>
          <div>
           {/* Sales */}
{/* <div className="dashboard-kpi-icon">
  <FiFileText size={22} />
</div> */}
<span className="dashboard-kpi-label">
              {t("purchase_invoices")}
            </span>
            <strong className="dashboard-kpi-value">
              {purchaseCount}
            </strong>

            <span className="dashboard-kpi-description">
              {t("total_purchase_invoices")}
            </span>
          </div>
        </div>

        <div className="dashboard-kpi-card">
<div className="dashboard-kpi-icon">
  <FiArrowDownCircle size={22} />
</div>
          <div>
            <span className="dashboard-kpi-label">
              {t("receivables")}
            </span>

            <strong className="dashboard-kpi-value">
{formatFinanceValue("receivables")}            </strong>

            <span className="dashboard-kpi-description">
              {t("customer_outstanding_balance")}
            </span>
          </div>
        </div>

        <div className="dashboard-kpi-card">
<div className="dashboard-kpi-icon">
  <FiArrowUpCircle size={22} />
</div>
          <div>
            <span className="dashboard-kpi-label">
              {t("payables")}
            </span>

            <strong className="dashboard-kpi-value">
{formatFinanceValue("payables")}            </strong>

            <span className="dashboard-kpi-description">
              {t("supplier_outstanding_balance")}
            </span>
          </div>
        </div>
      </div>

      {/* MAIN ANALYTICS */}
      <div className="dashboard-main-grid">
        {/* SALES OVERVIEW */}
        <div className="dashboard-panel dashboard-sales-panel">
          <div className="dashboard-panel-header">
            <div>
              <h2>{t("sales_overview")}</h2>
              <p>{t("monthly_sales_performance")}</p>
            </div>
          </div>

          <div className="dashboard-chart">
            <ResponsiveContainer width="100%" height={320}>
              <LineChart data={monthlySalesChartData}>
                <CartesianGrid
                  stroke="#E8EEF0"
                  strokeDasharray="4 4"
                  vertical={false}
                />

                <XAxis
                  dataKey="month"
                  axisLine={false}
                  tickLine={false}
                  tick={{
                    fill: "#64748B",
                    fontSize: 12,
                  }}
                />

                <YAxis
                  axisLine={false}
                  tickLine={false}
                  tick={{
                    fill: "#64748B",
                    fontSize: 12,
                  }}
                />

                <Tooltip />

                <Line
                  type="monotone"
                  dataKey="total"
                  stroke="#078B9A"
                  strokeWidth={3}
                  dot={{
                    r: 4,
                    fill: "#078B9A",
                    strokeWidth: 0,
                  }}
                  activeDot={{
                    r: 6,
                    fill: "#42B8C4",
                  }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* TOP SELLING */}
        <div className="dashboard-panel">
          <div className="dashboard-panel-header">
            <div>
              <h2>{t("top_selling_items")}</h2>
              <p>{t("best_performing_items")}</p>
            </div>
          </div>

          <div className="dashboard-chart">
            <ResponsiveContainer width="100%" height={320}>
              <BarChart
  data={topSellingChartData}
  layout="vertical"
  margin={{
    top: 10,
    right: 48,
    left: 8,
    bottom: 10,
  }}
>
                <XAxis type="number" hide />

     <YAxis
  type="category"
  dataKey="name"
  width={140}
  axisLine={false}
  tickLine={false}
  tick={<CustomItemTick />}
/>

                <Tooltip
                  cursor={{ fill: "rgba(14, 120, 133, 0.06)" }}
                  formatter={(value) => [
                    formatQuantity(value),
                    t("quantity", "Quantity"),
                  ]}
                />

                <Bar
                  dataKey="quantity"
                  fill="#0e7885"
                  radius={[0, 2, 2, 0]}
                  barSize={18}
                >
                  <LabelList
                    dataKey="quantity"
                    position="right"
                    formatter={formatQuantity}
                    style={{
                      fill: "#10151f",
                      fontSize: 12,
                      fontWeight: 600,
                      fontFamily: "JetBrains Mono, monospace",
                      // Keep numbers drawn after the bar end on RTL pages
                      direction: "ltr",
                    }}
                  />
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* BOTTOM SECTION */}
      <div className="dashboard-bottom-grid">
        {/* INVENTORY */}
        <div className="dashboard-panel">
          <div className="dashboard-panel-header">
            <div>
              <h2>{t("inventory_activity")}</h2>
              <p>{t("inventory_operations_summary")}</p>
            </div>
          </div>

          <div className="inventory-donut-wrapper">
            <ResponsiveContainer width="100%" height={260}>
              <PieChart>
                <Pie
                  data={operationChartData}
                  dataKey="value"
                  nameKey="name"
                  innerRadius={70}
                  outerRadius={100}
                  paddingAngle={4}
                  cornerRadius={7}
                >
                  {operationChartData.map((entry, index) => (
                    <Cell
                      key={index}
                      fill={COLORS[index % COLORS.length]}
                    />
                  ))}
                </Pie>

                <Tooltip />
              </PieChart>
            </ResponsiveContainer>

            <div className="inventory-donut-center">
              <strong>{inventoryCount}</strong>
              <span>{t("movements")}</span>
            </div>
          </div>

          <div className="dashboard-legend">
            {operationChartData.map((item, index) => (
              <div
                className="dashboard-legend-item"
                key={item.name}
              >
                <span
                  className="dashboard-legend-dot"
                  style={{
                    backgroundColor:
                      COLORS[index % COLORS.length],
                  }}
                />

                {item.name}
              </div>
            ))}
          </div>
        </div>

        {/* BUSINESS SUMMARY */}
        <div className="dashboard-panel">
          <div className="dashboard-panel-header">
            <div>
              <h2>{t("business_summary")}</h2>
              <p>{t("business_data_summary")}</p>
            </div>
          </div>

          <div className="dashboard-summary-list">
            <div className="dashboard-summary-row">
              <span>{t("items")}</span>
              <strong>{itemsCount}</strong>
            </div>

            <div className="dashboard-summary-row">
              <span>{t("customers")}</span>
              <strong>{customersCount}</strong>
            </div>

            <div className="dashboard-summary-row">
              <span>{t("suppliers")}</span>
              <strong>{suppliersCount}</strong>
            </div>

            <div className="dashboard-summary-row">
              <span>{t("inventory_movements")}</span>
              <strong>{inventoryCount}</strong>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default DashboardPage;