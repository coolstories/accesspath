(function () {
  "use strict";

  var KEY = "millbrook-booking";
  var page = document.body.getAttribute("data-page");

  function pad(n) { return String(n).padStart(2, "0"); }

  function isoDate(d) { return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()); }

  function prettyDate(value) {
    var parts = value.split("-");
    var d = new Date(Number(parts[0]), Number(parts[1]) - 1, Number(parts[2]));
    return d.toLocaleDateString("en-US", { weekday: "long", year: "numeric", month: "long", day: "numeric" });
  }

  function fillList(dl, rows) {
    dl.innerHTML = "";
    rows.forEach(function (row) {
      var dt = document.createElement("dt");
      var dd = document.createElement("dd");
      dt.textContent = row[0];
      dd.textContent = row[1];
      dl.appendChild(dt);
      dl.appendChild(dd);
    });
  }

  function rowsFor(b) {
    return [
      ["Service", b.serviceLabel],
      ["Clinician", b.clinicianLabel],
      ["Date", prettyDate(b.date)],
      ["Time", b.time],
      ["Name", b.name],
      ["Email", b.email]
    ];
  }

  function initBook() {
    var form = document.getElementById("booking-form");
    var review = document.getElementById("review");
    var dateInput = document.getElementById("date");
    var clinician = document.getElementById("clinician");
    var nameInput = document.getElementById("name");
    var emailInput = document.getElementById("email");
    var slotButtons = Array.prototype.slice.call(document.querySelectorAll(".slot"));
    var summary = document.getElementById("error-summary");
    var errorList = document.getElementById("error-list");
    var steps = document.querySelectorAll(".steps li");
    var selectedTime = "";
    var pending = null;

    var today = new Date();
    dateInput.min = isoDate(today);
    var max = new Date(today.getTime());
    max.setDate(max.getDate() + 90);
    dateInput.max = isoDate(max);

    var saved = null;
    try { saved = JSON.parse(sessionStorage.getItem(KEY + "-draft") || "null"); } catch (e) { saved = null; }
    if (saved) {
      var radio = document.querySelector('input[name="service"][value="' + saved.service + '"]');
      if (radio) radio.checked = true;
      clinician.value = saved.clinician || "any";
      dateInput.value = saved.date || "";
      nameInput.value = saved.name || "";
      emailInput.value = saved.email || "";
      if (saved.time) selectTime(saved.time);
    }

    function selectTime(time) {
      selectedTime = time;
      slotButtons.forEach(function (b) {
        b.setAttribute("aria-pressed", b.getAttribute("data-time") === time ? "true" : "false");
      });
      showError("slot-error", null, false);
    }

    slotButtons.forEach(function (b) {
      b.addEventListener("click", function () { selectTime(b.getAttribute("data-time")); });
    });

    function showError(id, input, on) {
      var el = document.getElementById(id);
      el.hidden = !on;
      if (input) input.setAttribute("aria-invalid", on ? "true" : "false");
    }

    [dateInput, nameInput, emailInput].forEach(function (input) {
      input.addEventListener("input", function () { showError(input.id + "-error", input, false); });
    });

    function setStep(name) {
      steps.forEach(function (li) {
        var s = li.getAttribute("data-step");
        li.classList.toggle("is-current", s === name);
        li.classList.toggle("is-done", name === "review" && s === "details");
      });
    }

    form.addEventListener("submit", function (ev) {
      ev.preventDefault();
      var problems = [];
      var first = null;
      var emailOk = emailInput.value.trim().search(/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/) === 0;

      var checks = [
        [!!dateInput.value && dateInput.validity.valid, "date-error", dateInput, "Choose a date for your appointment.", dateInput],
        [!!selectedTime, "slot-error", null, "Choose a time slot.", slotButtons.filter(function (b) { return !b.disabled; })[0]],
        [nameInput.value.trim().length > 1, "name-error", nameInput, "Enter your full name.", nameInput],
        [emailOk, "email-error", emailInput, "Enter a valid email address.", emailInput]
      ];
      checks.forEach(function (c) {
        showError(c[1], c[2], !c[0]);
        if (!c[0]) {
          problems.push(c[3]);
          if (!first) first = c[4];
        }
      });

      if (problems.length) {
        errorList.innerHTML = "";
        problems.forEach(function (p) {
          var li = document.createElement("li");
          li.textContent = p;
          errorList.appendChild(li);
        });
        summary.hidden = false;
        if (first) first.focus();
        return;
      }
      summary.hidden = true;

      var service = form.querySelector('input[name="service"]:checked');
      pending = {
        service: service.value,
        serviceLabel: service.parentNode.querySelector(".name").textContent,
        clinician: clinician.value,
        clinicianLabel: clinician.options[clinician.selectedIndex].text,
        date: dateInput.value,
        time: selectedTime,
        name: nameInput.value.trim(),
        email: emailInput.value.trim()
      };
      sessionStorage.setItem(KEY + "-draft", JSON.stringify(pending));
      fillList(document.getElementById("review-list"), rowsFor(pending));
      form.hidden = true;
      review.hidden = false;
      setStep("review");
      document.getElementById("review-title").focus();
    });

    document.getElementById("edit").addEventListener("click", function () {
      review.hidden = true;
      form.hidden = false;
      setStep("details");
      document.querySelector('input[name="service"]:checked').focus();
    });

    document.getElementById("confirm").addEventListener("click", function () {
      if (!pending) return;
      var alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
      var ref = "MB-";
      for (var i = 0; i < 6; i++) ref += alphabet.charAt(Math.floor(Math.random() * alphabet.length));
      pending.reference = ref;
      sessionStorage.setItem(KEY, JSON.stringify(pending));
      sessionStorage.removeItem(KEY + "-draft");
      window.location.href = "confirm.html";
    });
  }

  function initConfirm() {
    var booking = null;
    try { booking = JSON.parse(sessionStorage.getItem(KEY) || "null"); } catch (e) { booking = null; }
    if (!booking) {
      document.getElementById("empty").hidden = false;
      return;
    }
    document.getElementById("confirmed").hidden = false;
    document.getElementById("ref").textContent = booking.reference;
    document.getElementById("confirm-email").textContent = "A confirmation has been prepared for " + booking.email + ".";
    fillList(document.getElementById("confirm-list"), rowsFor(booking));
  }

  if (page === "book") initBook();
  if (page === "confirm") initConfirm();
})();
