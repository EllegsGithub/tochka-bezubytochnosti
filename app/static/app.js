// Подтверждение удаления без inline-скрипта: это позволяет включить CSP.
document.querySelectorAll("form[data-confirm]").forEach(form => {
  form.addEventListener("submit", event => {
    if (!window.confirm(form.dataset.confirm)) event.preventDefault();
  });
});

// На странице бизнес-плана начинаем с трёх строк и добавляем новые по запросу.
const addProductButton = document.querySelector("[data-add-product]");
if (addProductButton) {
  const productList = document.querySelector("#product-list");
  const template = document.querySelector("#product-row-template");
  const countLabel = document.querySelector(".product-count");
  const maximumProducts = 20;

  const refreshProductCount = () => {
    const count = productList.querySelectorAll(".product-row").length;
    countLabel.textContent = `${count} добавлено · максимум ${maximumProducts}`;
    addProductButton.disabled = count >= maximumProducts;
    addProductButton.textContent = count >= maximumProducts
      ? "Достигнут лимит в 20 товаров"
      : "＋ Добавить товар или услугу";
  };

  addProductButton.addEventListener("click", () => {
    const currentCount = productList.querySelectorAll(".product-row").length;
    if (currentCount >= maximumProducts) return;
    const newRow = template.content.cloneNode(true);
    const row = newRow.querySelector(".product-row");
    const nextNumber = currentCount + 1;
    row.querySelector(".product-num").textContent = String(nextNumber).padStart(2, "0");
    const fields = row.querySelectorAll("input");
    fields[0].setAttribute("aria-label", `Название товара ${nextNumber}`);
    fields[1].setAttribute("aria-label", `Цена ${nextNumber}`);
    fields[2].setAttribute("aria-label", `Переменные затраты ${nextNumber}`);
    fields[3].setAttribute("aria-label", `План продаж ${nextNumber}`);
    productList.appendChild(newRow);
    refreshProductCount();
    productList.lastElementChild.querySelector("input").focus();
  });

  refreshProductCount();
}
