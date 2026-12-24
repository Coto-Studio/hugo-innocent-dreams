const btnOpenModal = document.querySelector(".open-modal");
const notifyModal = document.querySelector(".notify-modal");

if (notifyModal != undefined && btnOpenModal != undefined) {
  btnOpenModal.addEventListener("click", () => {
    notifyModal.showModal();
  });

  const closeButtons = notifyModal.querySelectorAll(".close-modal-x, .close-modal");
  closeButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      notifyModal.close();
    });
  });
}

(function () {
  const subscribeModal = document.getElementById("subscribe-modal");
  const subscribeTriggers = document.querySelectorAll(".subscribe-trigger");

  if (!subscribeModal || subscribeTriggers.length === 0) return;

  subscribeTriggers.forEach((trigger) => {
    trigger.addEventListener("click", (e) => {
      e.preventDefault();
      subscribeModal.showModal();
    });
  });

  const closeBtn = subscribeModal.querySelector(".close-modal-x");
  if (closeBtn) {
    closeBtn.addEventListener("click", () => {
      subscribeModal.close();
    });
  }

  const cancelBtn = subscribeModal.querySelector(".close-modal");
  if (cancelBtn) {
    cancelBtn.addEventListener("click", () => {
      subscribeModal.close();
    });
  }

  subscribeModal.addEventListener("click", (e) => {
    if (e.target === subscribeModal) {
      subscribeModal.close();
    }
  });
})();
