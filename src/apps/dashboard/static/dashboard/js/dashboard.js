(() => {
  "use strict";
  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const api = window.BallumAPI;
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  let appData = {}, editor = null, deleteAction = null, restoreFocus = null, refreshing = false;
  const plural = { semester: "semesters", discipline: "disciplines", assignment: "assignments", grade: "grades", attendance: "attendance" };
  const titles = { semester: "Учебный семестр", discipline: "Дисциплина", assignment: "Учебное задание", grade: "Полученные баллы", attendance: "Отметка посещения" };

  function readData() {
    const node = $("#app-data");
    if (node) appData = JSON.parse(node.textContent);
  }
  function icon(name) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.classList.add("icon"); svg.setAttribute("aria-hidden", "true");
    const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
    use.setAttribute("href", `#i-${name}`); svg.append(use); return svg;
  }
  function toast(message, error = false) {
    const node = document.createElement("div"); node.className = `toast${error ? " is-error" : ""}`;
    node.setAttribute("role", error ? "alert" : "status");
    const text = document.createElement("span"); text.textContent = message;
    const close = document.createElement("button"); close.className = "icon-button";
    close.setAttribute("aria-label", "Закрыть уведомление"); close.append(icon("close"));
    let timer;
    const remove = () => { clearTimeout(timer); node.classList.add("is-leaving"); setTimeout(() => node.remove(), reducedMotion.matches ? 0 : 160); };
    close.addEventListener("click", remove); node.append(icon(error ? "alert" : "check"), text, close);
    $("#toast-stack")?.append(node);
    if (!error) {
      timer = setTimeout(remove, 4000);
      node.addEventListener("mouseenter", () => clearTimeout(timer));
      node.addEventListener("mouseleave", () => { timer = setTimeout(remove, 4000); });
      node.addEventListener("focusin", () => clearTimeout(timer));
      node.addEventListener("focusout", () => { timer = setTimeout(remove, 4000); });
    }
  }
  function setLoading(button, loading, label = "Сохраняем…") {
    if (!button) return;
    if (loading) { button.dataset.originalText = button.textContent; button.textContent = label; button.disabled = true; }
    else { button.textContent = button.dataset.originalText || "Сохранить"; button.disabled = false; }
  }
  function clearErrors(form) {
    $$(".field-error", form).forEach(node => node.remove());
    $$("[aria-invalid]", form).forEach(node => node.removeAttribute("aria-invalid"));
    const box = $(".form-errors", form); if (box) { box.hidden = true; box.replaceChildren(); box.classList.remove("form-success"); }
  }
  function showErrors(form, error) {
    const box = $(".form-errors", form); const errors = error.fields || { detail: "Не удалось связаться с сервером. Проверьте соединение и повторите попытку." };
    const messages = [];
    function flatten(value) { return typeof value === "string" ? value : Array.isArray(value) ? value.map(flatten).join(" ") : Object.values(value || {}).map(flatten).join(" "); }
    Object.entries(errors).forEach(([name, value]) => {
      const input = Array.from(form.elements).find(element => element.name === name);
      const message = flatten(value);
      if (input && input.closest(".field")) {
        input.setAttribute("aria-invalid", "true");
        const hint = document.createElement("span"); hint.className = "field-error"; hint.textContent = message;
        input.closest(".field").append(hint);
      } else messages.push(message);
    });
    if (box && messages.length) { box.textContent = messages.join(" "); box.hidden = false; }
    $("[aria-invalid]", form)?.focus();
  }
  function localDatetime(iso) {
    if (!iso) return "";
    const parts = new Intl.DateTimeFormat("sv-SE", { timeZone: appData.user?.timezone || "Europe/Moscow", year:"numeric", month:"2-digit", day:"2-digit", hour:"2-digit", minute:"2-digit", hourCycle:"h23" }).formatToParts(new Date(iso));
    const value = Object.fromEntries(parts.map(part => [part.type, part.value]));
    return `${value.year}-${value.month}-${value.day}T${value.hour}:${value.minute}`;
  }
  function makeField(name, label, { type = "text", value = "", required = false, options, hint, ...attributes } = {}) {
    const wrap = document.createElement("label"); wrap.className = "field"; wrap.append(document.createTextNode(label));
    const input = document.createElement(options ? "select" : type === "textarea" ? "textarea" : "input");
    input.name = name; if (!options && type !== "textarea") input.type = type;
    input.required = required;
    if (options) options.forEach(([optionValue, title]) => { const option = document.createElement("option"); option.value = optionValue; option.textContent = title; input.append(option); });
    input.value = value ?? "";
    Object.entries(attributes).forEach(([key, val]) => input.setAttribute(key, val));
    wrap.append(input);
    if (hint) { const small = document.createElement("small"); small.textContent = hint; wrap.append(small); }
    return wrap;
  }
  function openEditor(type, id = null, discipline = null) {
    readData();
    if (type !== "semester" && !appData.semester) return openEditor("semester");
    if (["assignment", "attendance"].includes(type) && !appData.disciplines.length) {
      toast("Сначала добавьте дисциплину."); return openEditor("discipline");
    }
    const records = appData[plural[type]] || [];
    const record = id ? records.find(row => row.id === id) : {};
    if (!record) return toast("Запись уже изменена. Обновите страницу.", true);
    const fields = $("#dialog-fields"); fields.replaceChildren();
    const add = (name, label, opts) => fields.append(makeField(name, label, opts));
    const subjectOptions = appData.disciplines.map(row => [row.id, row.name]);
    const defaultSubject = discipline || record.discipline || subjectOptions[0]?.[0];
    if (type === "semester") {
      add("name", "Название семестра", { value:record.name, required:true, maxlength:100, placeholder:"Например, Осенний семестр 2026" });
      add("course", "Курс", { type:"number", value:record.course || appData.user?.course || 1, min:1, max:8, required:true });
      add("starts_on", "Начало семестра", { type:"date", value:record.starts_on || appData.today, required:true });
      add("ends_on", "Окончание семестра", { type:"date", value:record.ends_on, required:true });
    } else if (type === "discipline") {
      add("name", "Название дисциплины", { value:record.name, required:true, maxlength:150, placeholder:"Например, Математический анализ" });
      add("teacher", "Преподаватель", { value:record.teacher, maxlength:150, placeholder:"Имя и фамилия" });
      add("description", "Дополнительная информация", { type:"textarea", value:record.description, maxlength:3000, placeholder:"Аудитория, ссылки, особенности предмета…" });
    } else if (type === "assignment") {
      add("discipline", "Дисциплина", { options:subjectOptions, value:defaultSubject, required:true });
      add("title", "Название работы", { value:record.title, required:true, maxlength:200, placeholder:"Например, Лабораторная работа № 1" });
      add("kind", "Тип работы", { options:appData.kinds, value:record.kind || "homework", required:true });
      add("max_score", "Максимальный балл", { type:"number", value:record.max_score, min:.01, max:100, step:.01, hint:"Оставьте пустым для задачи без баллов. Сумма максимумов работ предмета — до 100." });
      add("deadline", "Дедлайн", { type:"datetime-local", value:localDatetime(record.deadline), hint:`Необязательно. Часовой пояс: ${appData.user.timezone}.` });
      add("status", "Статус", { options:appData.statuses, value:record.status || "todo", required:true });
      add("description", "Описание", { type:"textarea", value:record.description, maxlength:5000, placeholder:"Что нужно сделать?" });
    } else if (type === "grade") {
      const occupied = new Set(appData.grades.filter(row => row.id !== id).map(row => row.assignment));
      const available = appData.assignments.filter(row => row.max_score !== null && !occupied.has(row.id));
      if (!available.length) {
        toast("Сначала создайте работу с максимальным баллом."); return openEditor("assignment", null, discipline);
      }
      add("assignment", "Учебная работа", { options:available.map(row => [row.id, `${row.title} · ${row.discipline_name} (до ${Number(row.max_score)})`]), value:record.assignment || available[0].id, required:true });
      add("score", "Полученный балл", { type:"number", value:record.score, min:0, max:100, step:.01, required:true, placeholder:"Например, 8,5" });
      add("received_on", "Дата результата", { type:"date", value:record.received_on || appData.today, max:appData.today, required:true });
      add("comment", "Комментарий", { type:"textarea", value:record.comment, maxlength:2000 });
    } else if (type === "attendance") {
      add("discipline", "Дисциплина", { options:subjectOptions, value:defaultSubject, required:true });
      add("occurred_at", "Дата и время занятия", { type:"datetime-local", value:localDatetime(record.occurred_at || new Date().toISOString()), max:localDatetime(new Date().toISOString()), required:true, hint:`Часовой пояс: ${appData.user.timezone}.` });
      add("status", "Отметка", { options:appData.attendanceStatuses, value:record.status || "present", required:true });
      const note = document.createElement("p"); note.className = "dialog-hint"; note.textContent = "Выбирайте «Пропуск со справкой», если уважительная причина подтверждена справкой. Это занятие не снижает посещаемость."; fields.append(note);
      add("comment", "Комментарий", { value:record.comment, maxlength:500, placeholder:"Необязательно" });
    }
    editor = { type, id }; $("#dialog-title").textContent = `${id ? "Редактировать" : "Добавить"}: ${titles[type].toLowerCase()}`;
    clearErrors($("#editor-form"));
    restoreFocus = document.activeElement;
    const dialog = $("#editor-dialog"); if (!dialog.open) dialog.showModal();
  }
  function closeDialog(dialog) {
    if (!dialog?.open) return;
    if (dialog.dataset.busy === "true") return;
    if (reducedMotion.matches) return dialog.close();
    dialog.classList.add("is-closing"); setTimeout(() => { dialog.close(); dialog.classList.remove("is-closing"); }, 150);
  }
  async function refreshWorkspace() {
    if (refreshing) return; refreshing = true;
    try {
      const response = await fetch(location.href, { credentials:"same-origin", headers:{ "X-Ballum-Fragment":"1" }, cache:"no-store" });
      if (response.redirected && new URL(response.url).pathname === "/login/") { location.assign("/login/"); return; }
      if (!response.ok) throw new Error("Не удалось обновить показатели.");
      const result = await response.json();
      $("#page-content").innerHTML = result.html;
      $$(".entrance", $("#page-content")).forEach(node => node.style.animation = "none");
      readData();
      const count = appData.assignments.filter(row => row.status !== "done").length;
      const nav = $(".nav-item[href='/assignments/']");
      let badge = $(".nav-count", nav);
      if (count && !badge) { badge = document.createElement("span"); badge.className = "nav-count"; nav.append(badge); }
      if (badge) { badge.textContent = count; badge.hidden = count === 0; }
      updateDeadlineLabels();
    } finally { refreshing = false; }
  }
  function updateDeadlineLabels() {
    $$("[data-deadline]").forEach(node => {
      const date = new Date(node.dataset.deadline), hours = (date - Date.now()) / 3600000;
      if (hours < 0) { node.textContent = "Срок прошёл"; node.classList.add("danger-text"); }
      else if (hours <= 24) node.textContent = `Осталось ${hours < 1 ? "меньше часа" : `${Math.ceil(hours)} ч`} · ${new Intl.DateTimeFormat("ru", {hour:"2-digit",minute:"2-digit",timeZone:appData.user?.timezone}).format(date)}`;
    });
  }
  async function withAction(button, action, message) {
    setLoading(button, true);
    try { await action(); await refreshWorkspace(); if (message) toast(message); }
    catch (error) { toast(error.fields ? Object.values(error.fields).flat().join(" ") : "Не удалось выполнить действие. Попробуйте ещё раз.", true); }
    finally { setLoading(button, false); }
  }

  $("#auth-form")?.addEventListener("submit", async event => {
    event.preventDefault(); const form = event.currentTarget; clearErrors(form);
    const mode = form.dataset.mode, button = $("button[type=submit]", form);
    const data = Object.fromEntries(new FormData(form));
    let path = `/api/auth/${mode === "register" ? "register" : "login"}/`;
    if (mode === "forgot") path = "/api/auth/password-reset/";
    if (mode === "reset") { path = "/api/auth/password-reset/confirm/"; data.uid = form.dataset.uid; data.token = form.dataset.token; }
    setLoading(button, true, mode === "login" ? "Входим…" : "Подождите…");
    try {
      const response = await api.request(path, { method:"POST", data });
      if (["login", "register"].includes(mode)) location.assign("/");
      else { const box = $(".form-errors", form); box.textContent = response.detail; box.classList.add("form-success"); box.hidden = false; if (mode === "reset") button.hidden = true; }
    } catch (error) { showErrors(form, error); }
    finally { setLoading(button, false); }
  });
  $("[data-toggle-password]")?.addEventListener("click", event => {
    const input = $("input[name=password]"); input.type = input.type === "password" ? "text" : "password";
    event.currentTarget.textContent = input.type === "password" ? "Показать" : "Скрыть";
    event.currentTarget.setAttribute("aria-label", input.type === "password" ? "Показать пароль" : "Скрыть пароль");
  });
  $("#editor-form")?.addEventListener("submit", async event => {
    event.preventDefault(); const form = event.currentTarget; clearErrors(form);
    const button = $("button[type=submit]", form), data = Object.fromEntries(new FormData(form));
    const { type, id } = editor;
    if (type === "discipline" && !id) data.semester = appData.semester;
    if (type === "assignment") { if (data.max_score === "") data.max_score = null; if (!data.deadline) data.deadline = null; }
    setLoading(button, true); $("#editor-dialog").dataset.busy = "true";
    let saved = false;
    try {
      const result = await api.request(`/api/${plural[type]}/${id ? `${id}/` : ""}`, { method:id ? "PATCH" : "POST", data });
      saved = true; $("#editor-dialog").dataset.busy = "false";
      closeDialog($("#editor-dialog"));
      if (type === "semester" && !id) { location.assign(`/?semester=${result.id}`); return; }
      await refreshWorkspace(); toast(id ? "Изменения сохранены" : "Запись добавлена");
    } catch (error) {
      if (saved) toast("Запись сохранена. Обновите страницу, чтобы увидеть актуальные показатели.", true);
      else showErrors(form, error);
    }
    finally { setLoading(button, false); $("#editor-dialog").dataset.busy = "false"; }
  });

  document.addEventListener("submit", async event => {
    if (event.target.id !== "profile-form") return;
    event.preventDefault(); const form = event.target; clearErrors(form);
    const button = $("button[type=submit]", form); setLoading(button, true);
    try { await api.request("/api/auth/me/", { method:"PATCH", data:Object.fromEntries(new FormData(form)) }); await refreshWorkspace(); toast("Профиль обновлён"); }
    catch (error) { showErrors(form, error); } finally { setLoading(button, false); }
  });
  document.addEventListener("change", event => {
    if (event.target.id === "semester-select") {
      const url = new URL(location.href); url.searchParams.set("semester", event.target.value);
      if (/^\/disciplines\/[^/]+\/$/.test(url.pathname)) url.pathname = "/disciplines/";
      url.searchParams.delete("discipline"); location.assign(url);
    }
  });
  document.addEventListener("click", async event => {
    const create = event.target.closest("[data-create]"); if (create) openEditor(create.dataset.create, null, create.dataset.discipline);
    const edit = event.target.closest("[data-edit]"); if (edit) openEditor(edit.dataset.edit, edit.dataset.id);
    if (event.target.closest("[data-close-dialog]")) closeDialog($("#editor-dialog"));
    if (event.target.closest("[data-close-confirm]")) closeDialog($("#confirm-dialog"));
    const remove = event.target.closest("[data-delete]");
    if (remove) {
      const { delete:type, id } = remove.dataset;
      $("#confirm-copy").textContent = type === "semester" ? "Семестр и все его дисциплины, задания, баллы и посещения будут удалены. Отменить действие нельзя." : type === "discipline" ? "Дисциплина и все её задания, баллы и посещения будут удалены. Отменить действие нельзя." : type === "assignment" ? "Задание и связанный с ним результат будут удалены. Отменить действие нельзя." : "Запись будет удалена, показатели пересчитаются. Отменить действие нельзя.";
      deleteAction = { type, id }; restoreFocus = remove; $("#confirm-dialog").showModal();
    }
    const cycle = event.target.closest("[data-cycle-status]");
    if (cycle) {
      const order = ["todo", "in_progress", "done"], status = order[(order.indexOf(cycle.dataset.status) + 1) % order.length];
      await withAction(cycle, () => api.request(`/api/assignments/${cycle.dataset.cycleStatus}/`, { method:"PATCH", data:{ status } }), "Статус обновлён");
    }
    const logout = event.target.closest("[data-logout]"); if (logout) {
      setLoading(logout, true, "Выходим…");
      try { await api.request("/api/auth/logout/", { method:"POST" }); location.assign("/login/"); }
      catch (error) { toast("Не удалось выйти. Повторите попытку.", true); setLoading(logout, false); }
    }
  });
  $("#confirm-delete")?.addEventListener("click", async event => {
    const { type, id } = deleteAction; const button = event.currentTarget; setLoading(button, true, "Удаляем…");
    $("#confirm-dialog").dataset.busy = "true";
    try {
      await api.request(`/api/${plural[type]}/${id}/`, { method:"DELETE" });
      $("#confirm-dialog").dataset.busy = "false"; closeDialog($("#confirm-dialog"));
      if (type === "semester") { location.assign("/profile/"); return; }
      if (type === "discipline" && location.pathname.includes(id)) { location.assign("/disciplines/"); return; }
      await refreshWorkspace(); toast("Запись удалена");
    } catch (error) { toast("Не удалось удалить запись. Повторите попытку.", true); }
    finally { setLoading(button, false); $("#confirm-dialog").dataset.busy = "false"; }
  });
  $$("dialog").forEach(dialog => {
    dialog.addEventListener("cancel", event => { event.preventDefault(); closeDialog(dialog); });
    dialog.addEventListener("click", event => { if (event.target === dialog) { const rect = dialog.getBoundingClientRect(); if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) closeDialog(dialog); } });
    dialog.addEventListener("close", () => { if (restoreFocus?.isConnected) restoreFocus.focus(); });
  });
  const mobile = window.matchMedia("(max-width: 920px)"), sidebar = $("#sidebar"), overlay = $(".mobile-overlay"), burger = $("[data-open-nav]");
  function setNav(open) {
    if (!sidebar) return;
    sidebar.classList.toggle("is-open", open); sidebar.inert = mobile.matches && !open;
    if (overlay) overlay.hidden = !open; burger?.setAttribute("aria-expanded", String(open));
    document.body.style.overflow = open ? "hidden" : "";
    if (open) $("a,button", sidebar)?.focus();
    else if (mobile.matches && sidebar.contains(document.activeElement)) burger?.focus();
  }
  burger?.addEventListener("click", () => setNav(true));
  $$("[data-close-nav]").forEach(node => node.addEventListener("click", () => setNav(false)));
  mobile.addEventListener("change", () => setNav(false)); setNav(false);
  document.addEventListener("keydown", event => {
    if (!sidebar?.classList.contains("is-open")) return;
    if (event.key === "Escape") setNav(false);
    if (event.key === "Tab") {
      const nodes = $$("a[href],button:not([disabled])", sidebar).filter(node => node.getClientRects().length);
      if (!event.shiftKey && document.activeElement === nodes.at(-1)) { event.preventDefault(); nodes[0].focus(); }
      else if (event.shiftKey && document.activeElement === nodes[0]) { event.preventDefault(); nodes.at(-1).focus(); }
    }
  });
  readData(); updateDeadlineLabels();
  // Recalculate only when a deadline crosses, preserving active forms and filters.
  let overdueSignature = "";
  function deadlineSignature() { return (appData.assignments || []).filter(task => task.status !== "done" && task.deadline && new Date(task.deadline) < new Date()).map(task => task.id).sort().join(","); }
  overdueSignature = deadlineSignature();
  if ($("[data-app]")) setInterval(async () => {
    if (document.hidden || $("dialog[open]") || document.activeElement?.matches("input,select,textarea") || $("#profile-form")) return;
    updateDeadlineLabels(); const signature = deadlineSignature();
    if (signature !== overdueSignature) { overdueSignature = signature; try { await refreshWorkspace(); } catch (error) { /* Retry on the next tick. */ overdueSignature = "retry"; } }
  }, 30000);
})();
