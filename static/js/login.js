/**
 * PoliCity — login.js
 * JWT 로그인 + 실패 횟수 표시 + 잠금 안내 + 챗봇 페이지 리다이렉트
 */
(function () {
  "use strict";

  const form       = document.querySelector(".login-form");
  const submitBtn  = form.querySelector(".login-submit");
  const emailInput = form.querySelector('input[name="email"]');
  const pwInput    = form.querySelector('input[name="password"]');

  /* ── 에러 메시지 ── */
  function showError(msg) {
    removeError();
    const el = document.createElement("p");
    el.id = "login-error";
    el.style.cssText = "margin:8px 0 0 0; color:#e53935; font-size:13px; font-weight:500; text-align:center;";
    el.textContent = msg;
    submitBtn.before(el);
  }

  function removeError() {
    const el = document.getElementById("login-error");
    if (el) el.remove();
  }

  /* ── CSRF ── */
  function getCsrf() {
    const el = document.querySelector('[name=csrfmiddlewaretoken]');
    return el ? el.value : "";
  }

  /* ── 입력 시 에러 제거 ── */
  emailInput.addEventListener("input", removeError);
  pwInput.addEventListener("input", removeError);

  /* ── 폼 제출 ── */
  form.addEventListener("submit", async function (e) {
    e.preventDefault();
    removeError();

    const email    = emailInput.value.trim();
    const password = pwInput.value;

    if (!email) {
      showError("이메일을 입력해주세요.");
      return;
    }
    if (!password) {
      showError("비밀번호를 입력해 주세요.");
      return;
    }

    submitBtn.disabled = true;
    submitBtn.textContent = "로그인 중...";

    try {
      const res = await fetch("/member/login/", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": getCsrf(),
        },
        body: JSON.stringify({ email, password }),
      });

      const data = await res.json();

      if (res.ok) {
        localStorage.setItem("access_token",  data.access);
        localStorage.setItem("refresh_token", data.refresh);
        localStorage.setItem("nickname",      data.nickname);
        window.location.href = "/chat/";
      } else {
        if (data.locked) {
          showError("로그인 실패 횟수 초과로 계정이 잠겼습니다. 비밀번호 찾기를 진행해주세요.");
        } else if (data.fail_count !== undefined) {
          showError(
            `이메일 또는 비밀번호가 일치하지 않습니다. 현재 로그인 실패 횟수는 ${data.fail_count}/5회입니다.`
          );
        } else {
          showError(data.error || "이메일 또는 비밀번호가 올바르지 않습니다.");
        }
      }
    } catch {
      showError("네트워크 오류가 발생했습니다. 다시 시도해 주세요.");
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = "로그인";
    }
  });

})();