import { apiFetch } from "../api";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import {
  FaPlus,
  FaBoxOpen,
  FaBoxes,
  FaWarehouse,
  FaShoppingCart,
  FaSearch,
  FaDollarSign,
  FaFilter,
} from "react-icons/fa";

import toast from "react-hot-toast";

import ItemForm from "../components/items/ItemForm.jsx";
import ItemsTable from "../components/items/ItemsTable.jsx";

const API_URL = "http://127.0.0.1:8000/api";

function ItemsPage({setPage, currentUser}) {
  const { t } = useTranslation();
  const canManageItems = currentUser?.role === "company_admin" && currentUser?.is_superuser !== true;
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [editingItem, setEditingItem] = useState(null);
  const [successMessage, setSuccessMessage] = useState(""); 
  const [deleteItemId, setDeleteItemId] = useState(null);
  const [search, setSearch] = useState("");

  const [sortBy, setSortBy] = useState({
    value: "newest",
    label: "Newest",
  });

  const [priceFilter, setPriceFilter] = useState({
    value: "all",
    label: "All Prices",
  });

  const [taxFilter, setTaxFilter] = useState({
    value: "all",
    label: "All Taxes",
  });

  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 5;

  useEffect(() => {
    apiFetch("/items/")
      .then((res) => res.json())
      .then((data) => {
      console.log("API DATA:", data);

      const itemsList = Array.isArray(data) ? data : data.results;

      console.log("ITEMS LIST:", itemsList);

      setItems(itemsList || []);
      setLoading(false);
})
      .catch((err) => {
        console.error(err);
        toast.error(t("failed_to_fetch_items"));
        setLoading(false);
      });
  }, []);

  const resetForm = () => {
    setEditingItem(null);
    setShowForm(false);
  };

  const handleDelete = (id) => {
  setDeleteItemId(id);
};

const confirmDelete = () => {
  if (!deleteItemId) return;

  apiFetch(`/items/${deleteItemId}/`, {
    method: "DELETE",
  })
    .then(async (res) => {
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        if (res.status === 400 && data.detail === "Item has related records and cannot be deleted.") {
          throw new Error("ITEM_IN_USE");
        }
        throw new Error("Delete failed");
      }

      setItems(
        items.filter((item) => item.id !== deleteItemId)
      );

      setDeleteItemId(null);
      setSuccessMessage(t("item_deleted_successfully"));
    })
    .catch((err) => {
      console.error(err);
      setDeleteItemId(null);
      toast.error(t(err.message === "ITEM_IN_USE" ? "item_cannot_delete_in_use" : "failed_to_delete_item"));
    });
};


  const handleEdit = (item) => {
    setEditingItem(item);
    setShowForm(true);
  };

  const getItemValidationError = (data) => {
    if (data.retail_price?.[0] === "Retail price cannot be negative.") return t("retail_price_cannot_be_negative");
    if (data.wholesale_price?.[0] === "Wholesale price cannot be negative.") return t("wholesale_price_cannot_be_negative");
    if (data.retail_tax_rate?.[0] === "Retail tax rate must be between 0 and 100.") return t("retail_tax_must_be_between_0_and_100");
    if (data.wholesale_tax_rate?.[0] === "Wholesale tax rate must be between 0 and 100.") return t("wholesale_tax_must_be_between_0_and_100");
    return null;
  };

  const handleSave = (itemData) => {

    if (editingItem) {
      
      apiFetch(`/items/${editingItem.id}/`, {
  method: "PUT",
  body: JSON.stringify({
    ...itemData,
    id: editingItem.id,
  }),
})
  .then(async (res) => {
    const data = await res.json();

    if (!res.ok) {
      const validationError = getItemValidationError(data);

      if (validationError) {
        toast.error(validationError);
      } else if (data.barcode) {
        toast.error(data.barcode[0]);
      } else if (data.code) {
        toast.error(t("item_code_exists"));
      } else {
        toast.error(t("failed_to_update_item"));
      }

      return null;
    }

    return data;
  })
  .then((updatedItem) => {
    if (!updatedItem) return;

    setItems(
      items.map((item) =>
        item.id === updatedItem.id ? updatedItem : item
      )
    );

    toast.success(t("item_updated_successfully"));
    resetForm();
  })
  .catch((err) => {
    console.error(err);
    toast.error(t("failed_to_update_item"));
  });
    } else {

  console.log(itemData);

  apiFetch("/items/", {
    method: "POST",

    body: JSON.stringify(itemData),
  })
    .then(async (res) => {
      const data = await res.json();

      if (!res.ok) {
        const validationError = getItemValidationError(data);

        if (validationError) {
          toast.error(validationError);
        } else if (data.code) {
          toast.error(t("item_code_exists"));
        } else if (data.name) {
          toast.error(data.name[0]);
        } else {
          toast.error(t("failed_to_add_item"));
        }

        return;
      }

      // نجاح الإضافة
      // نجاح الإضافة
      setItems([...items, data]);

      resetForm();

      setSuccessMessage(
        t("item_added_successfully")
      );

    })
    .catch((err) => {
      console.error(err);
    });

}
  };

  let filteredItems = items.filter(
    (item) =>
      item.name?.toLowerCase().includes(search.toLowerCase()) ||
      item.code?.toLowerCase().includes(search.toLowerCase())
  );

  if (priceFilter.value === "under50") {
    filteredItems = filteredItems.filter(
      (i) => Number(i.retail_price) < 50
    );
  }

  if (priceFilter.value === "over50") {
    filteredItems = filteredItems.filter(
      (i) => Number(i.retail_price) >= 50
    );
  }

  if (taxFilter.value === "low") {
    filteredItems = filteredItems.filter(
      (i) => Number(i.retail_tax_rate) < 10
    );
  }

  if (taxFilter.value === "high") {
    filteredItems = filteredItems.filter(
      (i) => Number(i.retail_tax_rate) >= 10
    );
  }

  if (sortBy.value === "newest") {
    filteredItems.sort((a, b) => b.id - a.id);
  }

  if (sortBy.value === "oldest") {
    filteredItems.sort((a, b) => a.id - b.id);
  }

  if (sortBy.value === "az") {
    filteredItems.sort((a, b) => a.name.localeCompare(b.name));
  }

  if (sortBy.value === "za") {
    filteredItems.sort((a, b) => b.name.localeCompare(a.name));
  }

  const totalPages = Math.ceil(filteredItems.length / itemsPerPage) || 1;

  const startIndex = (currentPage - 1) * itemsPerPage;
  const endIndex = startIndex + itemsPerPage;

  const currentItems = filteredItems.slice(startIndex, endIndex);
  const productsCount = items.filter(
    (item) => item.item_type === "product").length;

  const servicesCount = items.filter(
    (item) => item.item_type === "service").length;
  return (
    <>
   

        <div className="page-header">
          <div>
            <h1 className="page-title">{t("items")}</h1>
            <p className="page-subtitle">{t("manage_your_products")}</p>
          </div>

          {canManageItems && !showForm && (
            <button className="add-btn" onClick={() => setShowForm(true)}>
              <FaPlus />
              {t("add_item")}
            </button>
          )}
        </div>

        {/* <div className="stats-grid">
          <div className="stat-card">
            <div className="stat-icon blue">
              <FaBoxes />
            </div>
            <h3>{items.length}</h3>
            <p>{t("total_items")}</p>
          </div>

          <div className="stat-card">
            <div className="stat-icon green">
              <FaDollarSign />
            </div>
            <h3>
              $
              {items
                .reduce((t, i) => t + Number(i.retail_price || 0), 0)
                .toFixed(2)}
            </h3>
            <p>{t("total_retail_value")}</p>
          </div>

          <div className="stat-card">
            <div className="stat-icon purple">
              <FaFilter />
            </div>
            <h3>{filteredItems.length}</h3>
            <p>{t("filtered_items")}</p>
          </div>
        </div> */}
<div className="stats-grid">

  <div className="stat-card">
    <div className="stat-icon blue">
      <FaBoxes />
    </div>

    <h3>{items.length}</h3>

    <p>{t("total_items")}</p>
  </div>

  <div className="stat-card">
    <div className="stat-icon green">
      <FaBoxOpen />
    </div>

    <h3>{productsCount}</h3>

    <p>{t("products")}</p>
  </div>

  <div className="stat-card">
    <div className="stat-icon purple">
      <FaWarehouse />
    </div>

    <h3>{servicesCount}</h3>

    <p>{t("services")}</p>
  </div>

</div>
        {canManageItems && showForm && (
  <div className="modal-overlay">
    <div className="modal-content item-form-modal">
      <ItemForm
        editingItem={editingItem}
        onSave={handleSave}
        onCancel={resetForm}
      />
    </div>
  </div>
)}

        <div className="table-header">
          <div className="filters-row">
            <div className="search-box">
              <FaSearch />
              <input
                type="text"
                placeholder={t("search_items")}
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>

            <select
              className="filter-select"
              value={sortBy.value}
              onChange={(e) =>
                setSortBy({
                  value: e.target.value,
                  label: e.target.options[e.target.selectedIndex].text,
                })
              }
            >
              <option value="newest">{t("newest")}</option>
              <option value="oldest">{t("oldest")}</option>
              <option value="az">{t("A-Z")}</option>
              <option value="za">{t("Z-A")}</option>
            </select>

            <select
              className="filter-select"
              value={priceFilter.value}
              onChange={(e) =>
                setPriceFilter({
                  value: e.target.value,
                  label: e.target.options[e.target.selectedIndex].text,
                })
              }
            >
              <option value="all">{t("all_prices")}</option>
              <option value="under50">{t("under_$50")}</option>
              <option value="over50">{t("over_$50")}</option>
            </select>

            <select
              className="filter-select"
              value={taxFilter.value}
              onChange={(e) =>
                setTaxFilter({
                  value: e.target.value,
                  label: e.target.options[e.target.selectedIndex].text,
                })
              }
            >
              <option value="all">{t("all_taxes")}</option>
              <option value="low">{t("under_10%")}</option>
              <option value="high">{t("above_10%")}</option>
            </select>

            <button
              className="clear-btn"
              onClick={() => {
                setSearch("");
                setSortBy({ value: "newest", label: "Newest" });
                setPriceFilter({ value: "all", label: "All Prices" });
                setTaxFilter({ value: "all", label: "All Taxes" });
              }}
            >
              {t("clear")}
            </button>
          </div>
        </div>

        <div className="card table-wrapper">
          {loading ? (
            <div className="loading-state">Loading items...</div>
          ) : (
            <ItemsTable
              items={currentItems}
              canManageItems={canManageItems}
              onDelete={handleDelete}
              onEdit={handleEdit}
            />
          )}
        </div>

        <div className="pagination">
          <button
            onClick={() => setCurrentPage(currentPage - 1)}
            disabled={currentPage === 1}
          >
            {t("previous")}
          </button>

          <span>
            {t("page")} {currentPage} {t("of")} {totalPages}
          </span>

          <button
            onClick={() => setCurrentPage(currentPage + 1)}
            disabled={currentPage === totalPages}
          >
            {t("next")}
          </button>
        </div>
        {deleteItemId && (
  <div className="modal-overlay">
    <div className="modal-content delete-confirm-modal">

      <div className="delete-modal-icon">
        !
      </div>

      <h3>{t("confirm_delete")}</h3>

      <p className="delete-modal-message">
        {t("delete_item_confirmation")}
      </p>

      <div className="modal-actions">
        <button
          className="modal-btn cancel"
          onClick={() => setDeleteItemId(null)}
        >
          {t("cancel")}
        </button>

        <button
          className="modal-btn danger"
          onClick={confirmDelete}
        >
          {t("delete")}
        </button>
      </div>

    </div>
  </div>
)}
        {successMessage && (
  <div className="modal-overlay">
    <div className="modal-content success-modal">

      <div className="success-modal-icon">
        ✓
      </div>

      <h3>{t("success")}</h3>

      <p className="success-modal-message">
        {successMessage}
      </p>

      <div className="modal-actions">
        <button
          className="modal-btn primary"
          onClick={() =>
            setSuccessMessage("")
          }
        >
          {t("ok")}
        </button>
      </div>

    </div>
  </div>
)}

        </>
        
  );
}

export default ItemsPage;