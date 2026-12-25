"use strict";

const form = document.getElementById("loginForm");

const password = document.getElementById("password");

const toggle = document.getElementById("togglePassword");

const capsWarning = document.getElementById("capsWarning");

const submitButton = document.getElementById("signinButton");

const submitLabel = document.getElementById("signinLabel");


// Show and Hide Password

toggle.addEventListener("click", () => {

    const showing = password.type === "password";

    password.type = showing ? "text" : "password";

    toggle.textContent = showing ? "Hide" : "Show";

    toggle.setAttribute(
        "aria-pressed",
        String(showing)
    );

    toggle.setAttribute(
        "aria-label",
        showing ? "Hide password" : "Show password"
    );

});


// Detect Caps Lock

function checkCapsLock(event) {

    capsWarning.hidden =
        !event.getModifierState("CapsLock");

}

password.addEventListener("keydown", checkCapsLock);

password.addEventListener("keyup", checkCapsLock);

password.addEventListener("blur", () => {

    capsWarning.hidden = true;

});


// Login Submission

form.addEventListener("submit", () => {

    submitButton.disabled = true;

    submitButton.setAttribute("aria-busy", "true");

    submitLabel.textContent = "Signing in…";

});


// Restore Button State

window.addEventListener("pageshow", () => {

    submitButton.disabled = false;

    submitButton.removeAttribute("aria-busy");

    submitLabel.textContent = "Sign in";

});