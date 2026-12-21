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

// Для мгновенной обратной связи показываем расчёт до отправки обычной формы.
const calculatorForm = document.querySelector("form[novalidate]");
if (calculatorForm) {
  const preview = document.createElement("section");
  preview.className = "live-preview";
  preview.setAttribute("aria-live", "polite");
  preview.innerHTML = "<div><span class='preview-label'>ЧЕРНОВОЙ РАСЧЁТ</span><strong>Заполните цену и затраты</strong></div><div class='preview-metrics'></div>";
  calculatorForm.querySelector(".button").before(preview);
  const money = value => new Intl.NumberFormat("ru-RU", { maximumFractionDigits: 2 }).format(value) + " ₽";
  const getNumber = name => Number(calculatorForm.elements[name]?.value);
  const updatePreview = () => {
    const price = getNumber("price"), variable = getNumber("variable_cost"), fixed = getNumber("fixed_cost"), plan = getNumber("plan");
    const target = preview.querySelector(".preview-metrics");
    if (!(price > 0) || variable < 0 || fixed < 0 || plan < 0 || !Number.isFinite(price + variable + fixed + plan)) {
      preview.querySelector("strong").textContent = "Заполните цену и затраты";
      target.replaceChildren();
      return;
    }
    const margin = price - variable;
    const profit = margin * plan - fixed;
    const threshold = margin > 0 ? fixed / margin : null;
    const revenueAtBreakEven = threshold === null ? null : price * threshold;
    const safety = revenueAtBreakEven === null ? null : price * plan - revenueAtBreakEven;
    preview.querySelector("strong").textContent = margin > 0 ? `${Math.ceil(threshold).toLocaleString("ru-RU")} шт. до безубыточности` : "Конечной точки безубыточности нет";
    const metrics = [
      ["Прибыль по плану", money(profit), profit >= 0 ? "positive" : "negative"],
      ["Запас прочности", safety === null ? "—" : money(safety), safety !== null && safety < 0 ? "negative" : "positive"],
      ["Доля запаса", safety !== null && price * plan > 0 ? `${(safety / (price * plan) * 100).toFixed(2).replace(".", ",")}%` : "—", ""],
    ];
    target.replaceChildren(...metrics.map(([label, value, tone]) => {
      const item = document.createElement("div");
      const caption = document.createElement("small"); caption.textContent = label;
      const amount = document.createElement("b"); amount.textContent = value; amount.className = tone;
      item.append(caption, amount); return item;
    }));
  };
  calculatorForm.addEventListener("input", updatePreview);
  updatePreview();
}

// У сравнения одна база и максимум две альтернативы.
const comparisonForm = document.querySelector(".compare-picker form");
if (comparisonForm) {
  const baseInputs = [...comparisonForm.querySelectorAll('input[name="base"]')];
  const alternatives = [...comparisonForm.querySelectorAll('input[name="alternative"]')];
  const refreshAlternatives = () => {
    const base = comparisonForm.querySelector('input[name="base"]:checked')?.value;
    const selected = alternatives.filter(input => input.checked && input.value !== base);
    if (selected.length > 2) selected.at(-1).checked = false;
    alternatives.forEach(input => {
      input.disabled = input.value === base;
      if (input.disabled) input.checked = false;
    });
  };
  baseInputs.forEach(input => input.addEventListener("change", refreshAlternatives));
  alternatives.forEach(input => input.addEventListener("change", refreshAlternatives));
  refreshAlternatives();
}
