document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".publish-images__slot input[type='file']").forEach((input) => {
    input.addEventListener("change", () => {
      const file = input.files && input.files[0];
      if (!file) return;
      const slot = input.closest(".publish-images__slot");
      const preview = slot.querySelector("img");
      preview.src = URL.createObjectURL(file);
      preview.hidden = false;
      slot.classList.add("has-image");
    });
  });

  document.querySelectorAll("[data-count-for]").forEach((counter) => {
    const input = document.getElementById(counter.dataset.countFor);
    if (!input) return;
    const update = () => {
      const max = input.maxLength > 0 ? input.maxLength : "";
      counter.textContent = `${input.value.length}${max ? `/${max}` : ""}`;
    };
    input.addEventListener("input", update);
    update();
  });
});
