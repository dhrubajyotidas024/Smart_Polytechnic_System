document.addEventListener("DOMContentLoaded", function () {

    const form = document.getElementById("admissionForm");

    if (!form) return;

    const byId = (id) => document.getElementById(id);

    const steps = [...form.querySelectorAll("[data-admission-step]")];

    const progressSteps = [
        ...document.querySelectorAll("[data-progress-step]")
    ];

    const email = byId("email");
    const department = byId("department_id");
    const sameAddress = byId("same_address");
    const class12 = byId("has_class_12");
    const category = byId("category");
    const pwd = byId("pwd_status");

    const sendButton = byId("sendOtp");
    const verifyButton = byId("verifyOtp");
    const otpInput = byId("email_otp");
    const otpFields = byId("otpFields");

    const payment = byId("payment_confirmed");
    const declaration = byId("declaration");
    const submitButton = byId("submitApplication");

    let currentStep = 1;

    let otpEmail = "";
    let verifiedEmail = "";
    let verifiedUntil = 0;
    let resendAt = 0;

    let busy = false;
    let submitting = false;

    let selectedFee = 0;
    let lastEmail = normalizedEmail();
    let originalPresentAddress = null;

    const addressParts = [
        "address",
        "state",
        "district",
        "pin_code"
    ];

    const money = new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR",
        minimumFractionDigits: 2
    });

    // The wizard validates every step before final submission.

    form.noValidate = true;


    function normalizedEmail() {

        return email.value.trim().toLowerCase();

    }


    function emailVerified() {

        return verifiedEmail !== "" &&
            verifiedEmail === normalizedEmail() &&
            Date.now() < verifiedUntil;

    }


    // ==============================================
    // MULTI-STEP NAVIGATION
    // ==============================================

    function showStep(number, focusHeading = true) {

        if (number < 1 || number > steps.length) return;

        currentStep = number;

        steps.forEach((section) => {

            section.hidden =
                Number(section.dataset.admissionStep) !== number;

        });

        progressSteps.forEach((item) => {

            const step = Number(item.dataset.progressStep);

            item.classList.toggle("active", step === number);

            item.classList.toggle("completed", step < number);

            if (step === number) {

                item.setAttribute("aria-current", "step");

            } else {

                item.removeAttribute("aria-current");

            }

        });

        const heading = steps[number - 1].querySelector("h2");

        byId("stepStatus").textContent =
            "Step " + number + " of " + steps.length +
            " — " + heading.textContent.trim();

        refreshControls();

        if (focusHeading) {

            heading.focus({ preventScroll: true });

            byId("admissionProgress").scrollIntoView({

                behavior: "smooth",
                block: "start"

            });

        }

    }


    form.querySelectorAll("[data-step-next]").forEach((button) => {

        button.addEventListener("click", function () {

            if (validateStep(currentStep)) {

                showStep(currentStep + 1);

            }

        });

    });


    form.querySelectorAll("[data-step-back]").forEach((button) => {

        button.addEventListener("click", function () {

            showStep(currentStep - 1);

        });

    });


    // ==============================================
    // PERMANENT AND PRESENT ADDRESS
    // ==============================================

    function syncAddress() {

        addressParts.forEach((part) => {

            const permanent = byId("permanent_" + part);

            const present = byId("present_" + part);

            present.readOnly = sameAddress.checked;

            present.required = !sameAddress.checked;

            if (sameAddress.checked) {

                present.value = permanent.value;

                present.setCustomValidity("");

            }

        });

    }


    sameAddress.addEventListener("change", function () {

        if (sameAddress.checked) {

            originalPresentAddress = addressParts.map(

                (part) => byId("present_" + part).value

            );

        } else if (originalPresentAddress !== null) {

            addressParts.forEach((part, index) => {

                byId("present_" + part).value =
                    originalPresentAddress[index];

            });

            originalPresentAddress = null;

        }

        syncAddress();

    });


    addressParts.forEach((part) => {

        byId("permanent_" + part).addEventListener(
            "input",
            syncAddress
        );

    });


    // ==============================================
    // CONDITIONAL FORM FIELDS
    // ==============================================

    function setGroupActive(id, active) {

        const group = byId(id);

        group.hidden = !active;

        group.querySelectorAll("input, select, textarea")
            .forEach((field) => {

                field.disabled = !active;

                if (field.hasAttribute("data-required-when-active")) {

                    field.required = active;

                }

                if (!active) {

                    field.setCustomValidity("");

                    // Remove document selections which no longer apply.

                    if (field.type === "file") {

                        field.value = "";

                    }

                }

            });

    }


    function syncConditionalFields() {

        // Class 12 details and documents

        setGroupActive("class12Fields", class12.checked);

        setGroupActive("class12Documents", class12.checked);


        // Category certificate

        const certificateRequired = [

            "obc",
            "mobc",
            "sc",
            "st_p",
            "st_h",
            "ews"

        ].includes(category.value);

        setGroupActive(
            "categoryCertificateField",
            certificateRequired
        );


        // PwD information and certificate

        setGroupActive("pwdDetails", pwd.value === "yes");

        setGroupActive(
            "disabilityCertificateField",
            pwd.value === "yes"
        );

    }


    [class12, category, pwd].forEach((field) => {

        field.addEventListener(
            "change",
            syncConditionalFields
        );

    });


    // ==============================================
    // DATE OF BIRTH VALIDATION
    // ==============================================

    const yesterday = new Date();

    yesterday.setDate(yesterday.getDate() - 1);

    byId("date_of_birth").max = [

        yesterday.getFullYear(),

        String(
            yesterday.getMonth() + 1
        ).padStart(2, "0"),

        String(
            yesterday.getDate()
        ).padStart(2, "0")

    ].join("-");


    // ==============================================
    // DOCUMENT VALIDATION
    // ==============================================

    function validateFile(field) {

        field.setCustomValidity("");

        if (field.disabled || !field.files.length) return;

        const file = field.files[0];

        const maxBytes = Number(field.dataset.maxBytes);

        if (file.size === 0 || file.size > maxBytes) {

            field.setCustomValidity(

                "Select a non-empty file no larger than 2 MB."

            );

            return;

        }

        const allowed = field.accept.includes(".pdf")

            ? /\.pdf$/i

            : /\.(jpg|jpeg|png)$/i;

        if (!allowed.test(file.name)) {

            field.setCustomValidity(

                "Select a file in the accepted format."

            );

        }

    }


    // ==============================================
    // CONTACT AND ACADEMIC FIELD VALIDATION
    // ==============================================

    function validateRelatedFields() {

        const alternateEmail = byId("alternate_email");

        const alternatePhone = byId("alternate_phone");


        // Alternate email must be different.

        alternateEmail.setCustomValidity(

            alternateEmail.value.trim() &&

            alternateEmail.value.trim().toLowerCase() ===
                normalizedEmail()

                ? "Alternate email must be different from primary email."

                : ""

        );


        // Alternate mobile number must be different.

        alternatePhone.setCustomValidity(

            alternatePhone.value.trim() &&

            alternatePhone.value.trim() === byId("phone").value.trim()

                ? "Alternate mobile number must be different."

                : ""

        );


        // Passing year validation

        const year10 = byId("class_10_passing_year");

        const year12 = byId("class_12_passing_year");

        const maxYear = new Date().getFullYear();


        [year10, year12].forEach((field) => {

            field.setCustomValidity("");

            if (

                !field.disabled &&
                field.value &&

                (
                    !/^[0-9]{4}$/.test(field.value) ||

                    Number(field.value) < 1900 ||

                    Number(field.value) > maxYear
                )

            ) {

                field.setCustomValidity(

                    "Enter a valid passing year."

                );

            }

        });


        if (

            !year12.disabled &&

            year12.value &&

            year10.value &&

            Number(year12.value) < Number(year10.value)

        ) {

            year12.setCustomValidity(

                "Class 12 passing year cannot precede Class 10."

            );

        }

    }


    // ==============================================
    // STEP VALIDATION
    // ==============================================

    function validateStep(number) {

        syncAddress();

        syncConditionalFields();

        validateRelatedFields();

        updateFeeSummary();

        const fields = steps[number - 1].querySelectorAll(

            "input, select, textarea"

        );

        for (const field of fields) {

            if (field.disabled || field === otpInput) continue;

            if (field.type === "file") {

                validateFile(field);

            }

            if (!field.checkValidity()) {

                showStep(number, false);

                field.reportValidity();

                return false;

            }

        }

        return true;

    }


    form.addEventListener(

        "input",
        validateRelatedFields

    );


    form.querySelectorAll('input[type="file"]')
        .forEach((field) => {

            field.addEventListener("change", function () {

                validateFile(field);

                if (!field.disabled) {

                    field.reportValidity();

                }

            });

        });


    // ==============================================
    // AUTOMATIC ANNUAL ADMISSION FEE
    // ==============================================

    function updateFeeSummary() {

        const option = department.options[
            department.selectedIndex
        ];

        selectedFee = Number(option?.dataset.fee || 0);

        const feeAvailable =

            Number.isFinite(selectedFee) && selectedFee > 0;


        byId("paymentProgramme").textContent = department.value

            ? option.textContent.trim()

            : "Not selected";


        const amount = feeAvailable

            ? money.format(selectedFee)

            : "—";


        byId("annualFee").textContent = amount;

        byId("totalFee").textContent = amount;


        byId("programmeFeeHint").textContent = feeAvailable

            ? "Annual demonstration fee: " + amount

            : department.value

                ? "The annual fee is not configured for this programme."

                : "Select a programme to view its annual demonstration fee.";


        department.setCustomValidity(

            department.value && !feeAvailable

                ? "Admission fee has not been configured for this programme."

                : ""

        );


        refreshControls();

    }


    department.addEventListener("change", function () {

        payment.checked = false;

        updateFeeSummary();

    });


    // ==============================================
    // OTP STATUS MESSAGES
    // ==============================================

    function otpStatus(message, type = "") {

        const status = byId("otpStatus");

        status.textContent = message;

        status.className =

            "verification-status" +

            (type ? " " + type : "");

    }


    // ==============================================
    // OTP, PAYMENT AND SUBMISSION BUTTON STATES
    // ==============================================

    function refreshControls() {

        // Expire verified email after 30 minutes.

        if (verifiedEmail && Date.now() >= verifiedUntil) {

            verifiedEmail = "";

            verifiedUntil = 0;

            otpEmail = "";

            otpInput.value = "";

            payment.checked = false;

            otpStatus(

                "Email verification expired. Request a new OTP.",

                "error"

            );

        }


        const verified = emailVerified();

        const countdown = Math.max(

            0,

            Math.ceil((resendAt - Date.now()) / 1000)

        );


        const hasChallenge =

            otpEmail !== "" &&

            otpEmail === normalizedEmail();


        byId("verificationEmail").textContent =

            normalizedEmail() || "Not entered";


        sendButton.disabled =

            busy ||

            submitting ||

            verified ||

            countdown > 0 ||

            !email.value.trim() ||

            !email.checkValidity();


        sendButton.textContent = verified

            ? "Email Verified"

            : countdown > 0

                ? "Resend in " + countdown + "s"

                : hasChallenge

                    ? "Resend OTP"

                    : "Send OTP";


        otpFields.hidden = !hasChallenge || verified;


        otpInput.disabled =

            busy || submitting || otpFields.hidden;


        verifyButton.disabled =

            busy || submitting || otpFields.hidden;


        // Payment is enabled only after email verification.

        const canPay =

            verified &&

            Number.isFinite(selectedFee) &&

            selectedFee > 0;


        payment.disabled = !canPay || busy || submitting;


        if (!canPay) {

            payment.checked = false;

        }


        submitButton.disabled =

            submitting ||

            busy ||

            !canPay ||

            !payment.checked ||

            !declaration.checked;


        if (!submitting) {

            byId("formStatus").textContent = !verified

                ? "Verify your email to continue."

                : !canPay

                    ? "Select a programme with a configured fee."

                    : !payment.checked || !declaration.checked

                        ? "Confirm the simulated payment and declaration."

                        : "Your application is ready to submit.";

        }

    }


    // ==============================================
    // RESET VERIFICATION IF EMAIL IS CHANGED
    // ==============================================

    email.addEventListener("input", function () {

        if (normalizedEmail() !== lastEmail) {

            const hadVerification = Boolean(

                otpEmail || verifiedEmail

            );

            lastEmail = normalizedEmail();

            otpEmail = "";

            verifiedEmail = "";

            verifiedUntil = 0;

            otpInput.value = "";

            payment.checked = false;


            if (hadVerification) {

                otpStatus(

                    "Email address changed. Request a new OTP.",

                    "error"

                );

            } else {

                otpStatus("");

            }

        }

        refreshControls();

    });


    // ==============================================
    // SEND AND VERIFY EMAIL OTP
    // ==============================================

    async function handleOtp(action) {

        if (busy || submitting) return;


        if (!email.checkValidity()) {

            showStep(1, false);

            email.reportValidity();

            return;

        }


        const recipient = normalizedEmail();

        const code = otpInput.value.trim();


        if (action === "send" && Date.now() < resendAt) {

            return;

        }


        if (

            action === "verify" &&

            (
                otpEmail !== recipient ||

                !/^[0-9]{6}$/.test(code)
            )

        ) {

            otpStatus(

                "Enter the six-digit verification code.",

                "error"

            );

            otpInput.focus();

            return;

        }


        busy = true;


        if (action === "send") {

            resendAt = Date.now() + 60000;

            verifiedEmail = "";

            verifiedUntil = 0;

            payment.checked = false;

            otpInput.value = "";

        }


        otpStatus(

            action === "send"

                ? "Sending verification OTP..."

                : "Verifying your email..."

        );


        refreshControls();


        try {

            const body = new URLSearchParams();


            // Include CSRF token for Flask-WTF.

            body.set(

                "csrf_token",

                form.elements["csrf_token"].value

            );


            body.set("action", action);

            body.set("email", recipient);


            if (action === "verify") {

                body.set("otp", code);

            }


            // Send data to Flask without refreshing the page.

            const response = await fetch(

                form.dataset.verificationUrl,

                {

                    method: "POST",

                    credentials: "same-origin",

                    headers: {

                        "Accept": "application/json"

                    },

                    body: body

                }

            );


            const result = await response.json();


            // Ignore a response if the email was changed.

            if (normalizedEmail() !== recipient) return;


            if (!response.ok || !result.ok) {

                if (

                    action === "send" &&

                    response.status !== 429

                ) {

                    otpEmail = "";

                }


                otpStatus(

                    result.message ||

                    "Verification failed. Please try again.",

                    "error"

                );

                return;

            }


            // OTP sent successfully

            if (action === "send") {

                otpEmail = recipient;

                otpInput.value = "";

                otpStatus(result.message, "success");

            }


            // Email verified successfully

            else {

                verifiedEmail = recipient;

                verifiedUntil = Date.now() + 30 * 60 * 1000;

                otpInput.value = "";

                otpStatus(result.message, "success");

            }

        }


        catch (error) {

            if (normalizedEmail() === recipient) {

                otpStatus(

                    "Unable to complete verification. Please try again. " +

                    "If your session expired, reload the form.",

                    "error"

                );

            }

        }


        finally {

            busy = false;

            refreshControls();


            if (

                action === "send" &&

                !otpFields.hidden &&

                currentStep === 5

            ) {

                otpInput.focus();

            }

        }

    }


    // Send OTP button

    sendButton.addEventListener("click", function () {

        handleOtp("send");

    });


    // Verify OTP button

    verifyButton.addEventListener("click", function () {

        handleOtp("verify");

    });


    // Allow only six numeric digits in the OTP field.

    otpInput.addEventListener("input", function () {

        otpInput.value = otpInput.value

            .replace(/[^0-9]/g, "")

            .slice(0, 6);

    });


    // Pressing Enter also verifies the OTP.

    otpInput.addEventListener("keydown", function (event) {

        if (event.key === "Enter") {

            event.preventDefault();

            handleOtp("verify");

        }

    });


    // Payment and declaration checkboxes

    payment.addEventListener("change", refreshControls);

    declaration.addEventListener("change", refreshControls);


    // ==============================================
    // FINAL APPLICATION SUBMISSION
    // ==============================================

    form.addEventListener("submit", function (event) {

        if (submitting || busy) {

            event.preventDefault();

            return;

        }


        if (currentStep !== steps.length) {

            event.preventDefault();

            if (validateStep(currentStep)) {

                showStep(currentStep + 1);

            }

            return;

        }


        // Validate all previous sections before submission.

        for (let number = 1; number < steps.length; number++) {

            if (!validateStep(number)) {

                event.preventDefault();

                return;

            }

        }


        refreshControls();


        // Email verification is mandatory.

        if (!emailVerified()) {

            event.preventDefault();

            otpStatus(

                "Verify your email before submitting.",

                "error"

            );

            return;

        }


        // Ensure payment and declaration are confirmed.

        if (

            !validateStep(steps.length) ||

            selectedFee <= 0 ||

            !Number.isFinite(selectedFee) ||

            !payment.checked ||

            !declaration.checked

        ) {

            event.preventDefault();

            return;

        }


        // Prevent duplicate form submission.

        // Do not disable payment or other submitted form fields.

        submitting = true;

        submitButton.disabled = true;

        submitButton.textContent = "Submitting Application...";


        byId("formStatus").textContent =

            "Saving application and simulated payment. Please wait.";


        sendButton.disabled = true;

        verifyButton.disabled = true;


        form.querySelectorAll(

            "[data-step-back], [data-step-next]"

        ).forEach((button) => {

            button.disabled = true;

        });

        // Native form submission sends the information and files to Flask.

    });


    // ==============================================
    // INITIALISE ADMISSION FORM
    // ==============================================

    syncAddress();

    syncConditionalFields();

    updateFeeSummary();

    showStep(1, false);


    // Update the OTP resend countdown and verification expiry.

    window.setInterval(function () {

        if (!submitting) {

            refreshControls();

        }

    }, 1000);

});