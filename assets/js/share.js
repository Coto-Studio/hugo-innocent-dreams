(function () {
  const shareModal = document.getElementById("share-modal");
  const shareTriggers = document.querySelectorAll(".share-trigger");
  const copyUrlBtn = document.querySelector(".copy-url-btn");
  const shareUrlInput = document.getElementById("share-url-input");
  const nativeShareBtn = document.querySelector(".native-share-btn");

  if (!shareModal || shareTriggers.length === 0) return;

  const shareData = {
    title: document.title,
    text: document
      .querySelector('meta[property="og:description"]')
      ?.getAttribute("content"),
    url: window.location.origin,
  };

  function canUseWebShare() {
    try {
      return navigator.share && navigator.canShare && navigator.canShare(shareData);
    } catch {
      return false;
    }
  }

  shareTriggers.forEach((trigger) => {
    trigger.addEventListener("click", (e) => {
      e.preventDefault();
      shareModal.showModal();
    });
  });

  const closeBtn = shareModal.querySelector(".close-modal-x");
  if (closeBtn) {
    closeBtn.addEventListener("click", () => {
      shareModal.close();
    });
  }

  shareModal.addEventListener("click", (e) => {
    if (e.target === shareModal) {
      shareModal.close();
    }
  });

  shareModal.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      shareModal.close();
    }
  });

  if (nativeShareBtn) {
    if (canUseWebShare()) {
      nativeShareBtn.style.display = "";
      const ignoreCancelledShare = () => {};
      nativeShareBtn.addEventListener("click", () => {
        navigator.share(shareData).catch(ignoreCancelledShare);
      });
    } else {
      nativeShareBtn.style.display = "none";
    }
  }

  if (copyUrlBtn && shareUrlInput) {
    copyUrlBtn.addEventListener("click", async () => {
      const copyText = copyUrlBtn.querySelector(".copy-text");

      try {
        await navigator.clipboard.writeText(shareUrlInput.value);
        copyText.textContent = "Copied!";
        copyUrlBtn.classList.add("copied");

        setTimeout(() => {
          copyText.textContent = "Copy Link";
          copyUrlBtn.classList.remove("copied");
        }, 2000);
      } catch {
        shareUrlInput.select();
        document.execCommand("copy");
        copyText.textContent = "Copied!";

        setTimeout(() => {
          copyText.textContent = "Copy Link";
        }, 2000);
      }
    });
  }

  const footerCopyBtn = document.querySelector(".copy-url-footer");
  if (footerCopyBtn) {
    footerCopyBtn.addEventListener("click", async (e) => {
      e.preventDefault();
      const url = footerCopyBtn.dataset.url || window.location.origin;

      try {
        await navigator.clipboard.writeText(url);
        footerCopyBtn.classList.add("copied");

        setTimeout(() => {
          footerCopyBtn.classList.remove("copied");
        }, 2000);
      } catch {
        const textarea = document.createElement("textarea");
        textarea.value = url;
        document.body.appendChild(textarea);
        textarea.select();
        document.execCommand("copy");
        document.body.removeChild(textarea);
        footerCopyBtn.classList.add("copied");

        setTimeout(() => {
          footerCopyBtn.classList.remove("copied");
        }, 2000);
      }
    });
  }
})();
