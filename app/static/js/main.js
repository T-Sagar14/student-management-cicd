(() => {
    "use strict";

    const FIELD_IDS = [
        "usn",
        "full_name",
        "email",
        "phone",
        "guardian_phone",
        "department",
        "semester",
        "cgpa",
        "attendance",
    ];
    const MAX_PHOTO_BYTES = 2 * 1024 * 1024;

    const state = {
        students: [],
        currentPage: 1,
        pageSize: 5,
        deleteTargetId: null,
        activeProfileStudent: null,
        searchTimer: null,
        departmentChart: null,
        cgpaChart: null,
    };

    const elements = {
        tableBody: document.getElementById("studentsTableBody"),
        tableWrapper: document.getElementById("tableWrapper"),
        tableLoading: document.getElementById("tableLoading"),
        emptyState: document.getElementById("emptyState"),
        recordsCountLabel: document.getElementById("recordsCountLabel"),
        lowAttendanceAlertBtn: document.getElementById("lowAttendanceAlertBtn"),
        lowAttendanceBadgeText: document.getElementById("lowAttendanceBadgeText"),
        paginationFooter: document.getElementById("paginationFooter"),
        paginationControls: document.getElementById("paginationControls"),
        pageSizeSelect: document.getElementById("pageSizeSelect"),
        pageRangeLabel: document.getElementById("pageRangeLabel"),
        statTotalStudents: document.getElementById("statTotalStudents"),
        statDeptSummary: document.getElementById("statDeptSummary"),
        statAvgAttendance: document.getElementById("statAvgAttendance"),
        avgAttendanceBar: document.getElementById("avgAttendanceBar"),
        statLowAttendanceNote: document.getElementById("statLowAttendanceNote"),
        statAvgCgpa: document.getElementById("statAvgCgpa"),
        avgCgpaBar: document.getElementById("avgCgpaBar"),
        statTopDept: document.getElementById("statTopDept"),
        statHonors: document.getElementById("statHonors"),
        statHonorsPct: document.getElementById("statHonorsPct"),
        activeDeptBadge: document.getElementById("activeDeptBadge"),
        spotlightName: document.getElementById("spotlightName"),
        spotlightMeta: document.getElementById("spotlightMeta"),
        spotlightCgpa: document.getElementById("spotlightCgpa"),
        spotlightAvatar: document.getElementById("spotlightAvatar"),
        tierDistinction: document.getElementById("tierDistinction"),
        tierFirstClass: document.getElementById("tierFirstClass"),
        tierSecondClass: document.getElementById("tierSecondClass"),
        healthBadge: document.getElementById("healthBadge"),
        currentDateBadge: document.getElementById("currentDateBadge"),
        searchForm: document.getElementById("searchForm"),
        searchInput: document.getElementById("searchInput"),
        departmentFilter: document.getElementById("departmentFilter"),
        semesterFilter: document.getElementById("semesterFilter"),
        attendanceFilter: document.getElementById("attendanceFilter"),
        sortSelect: document.getElementById("sortSelect"),
        clearSearchBtn: document.getElementById("clearSearchBtn"),
        studentForm: document.getElementById("studentForm"),
        studentId: document.getElementById("studentId"),
        removePhotoFlag: document.getElementById("removePhotoFlag"),
        photoInput: document.getElementById("photoInput"),
        photoPreviewWrap: document.getElementById("photoPreviewWrap"),
        removePhotoBtn: document.getElementById("removePhotoBtn"),
        photoError: document.getElementById("photoError"),
        studentModalEl: document.getElementById("studentModal"),
        studentModalLabel: document.getElementById("studentModalLabel"),
        formAlert: document.getElementById("formAlert"),
        saveStudentBtn: document.getElementById("saveStudentBtn"),
        saveStudentBtnLabel: document.getElementById("saveStudentBtnLabel"),
        saveSpinner: document.getElementById("saveSpinner"),
        cgpaInput: document.getElementById("cgpa"),
        cgpaTierPreview: document.getElementById("cgpaTierPreview"),
        viewStudentModalEl: document.getElementById("viewStudentModal"),
        profileAvatar: document.getElementById("profileAvatar"),
        profileName: document.getElementById("profileName"),
        profileUsn: document.getElementById("profileUsn"),
        profileTierBadge: document.getElementById("profileTierBadge"),
        profileDept: document.getElementById("profileDept"),
        profileSemester: document.getElementById("profileSemester"),
        profileCgpa: document.getElementById("profileCgpa"),
        profileAttendance: document.getElementById("profileAttendance"),
        profilePhone: document.getElementById("profilePhone"),
        profileGuardianPhone: document.getElementById("profileGuardianPhone"),
        profileEmail: document.getElementById("profileEmail"),
        profileAttendanceHistory: document.getElementById("profileAttendanceHistory"),
        profileEditBtn: document.getElementById("profileEditBtn"),
        profileDeleteBtn: document.getElementById("profileDeleteBtn"),
        profileAttendanceBtn: document.getElementById("profileAttendanceBtn"),
        notificationsModalEl: document.getElementById("notificationsModal"),
        notificationsList: document.getElementById("notificationsList"),
        smsProviderBadge: document.getElementById("smsProviderBadge"),
        alertsBadgeCount: document.getElementById("alertsBadgeCount"),
        overridePhoneInput: document.getElementById("overridePhoneInput"),
        overridePhoneStatusText: document.getElementById("overridePhoneStatusText"),
        registerOverridePhoneInput: document.getElementById("registerOverridePhoneInput"),
        registerAlertTargetHint: document.getElementById("registerAlertTargetHint"),
        dailyAttendanceModalEl: document.getElementById("dailyAttendanceModal"),
        registerDate: document.getElementById("registerDate"),
        registerDept: document.getElementById("registerDept"),
        registerList: document.getElementById("registerList"),
        registerSummaryLabel: document.getElementById("registerSummaryLabel"),
        markAllPresentBtn: document.getElementById("markAllPresentBtn"),
        markAllAbsentBtn: document.getElementById("markAllAbsentBtn"),
        saveDailyRegisterBtn: document.getElementById("saveDailyRegisterBtn"),
        attendanceModalEl: document.getElementById("attendanceModal"),
        attendanceForm: document.getElementById("attendanceForm"),
        attendanceStudentId: document.getElementById("attendanceStudentId"),
        attendanceStudentName: document.getElementById("attendanceStudentName"),
        attendanceStudentUsn: document.getElementById("attendanceStudentUsn"),
        attendanceLiveBadge: document.getElementById("attendanceLiveBadge"),
        attendanceSlider: document.getElementById("attendanceSlider"),
        attendanceQuickInput: document.getElementById("attendanceQuickInput"),
        saveAttendanceBtn: document.getElementById("saveAttendanceBtn"),
        deleteModalEl: document.getElementById("deleteModal"),
        deleteStudentSummary: document.getElementById("deleteStudentSummary"),
        confirmDeleteBtn: document.getElementById("confirmDeleteBtn"),
        toastContainer: document.getElementById("toastContainer"),
    };

    const studentModal = new bootstrap.Modal(elements.studentModalEl);
    const viewStudentModal = new bootstrap.Modal(elements.viewStudentModalEl);
    const notificationsModal = new bootstrap.Modal(elements.notificationsModalEl);
    const dailyAttendanceModal = new bootstrap.Modal(elements.dailyAttendanceModalEl);
    const attendanceModal = new bootstrap.Modal(elements.attendanceModalEl);
    const deleteModal = new bootstrap.Modal(elements.deleteModalEl);

    async function apiFetch(url, options = {}) {
        const response = await fetch(url, options);
        if (response.status === 401) {
            window.location.href = "/login";
            throw new Error("Session expired. Redirecting to login...");
        }
        return response;
    }

    function escapeHtml(value) {
        return String(value ?? "")
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#39;");
    }

    function getInitials(name) {
        const parts = String(name || "").trim().split(/\s+/).filter(Boolean);
        if (parts.length === 0) return "ST";
        if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
        return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
    }

    function renderAvatarContent(photoUrl, fullName) {
        if (photoUrl) {
            return `<img src="${escapeHtml(photoUrl)}" alt="${escapeHtml(fullName)}">`;
        }
        return escapeHtml(getInitials(fullName));
    }

    function getCgpaTier(cgpaValue) {
        const score = Number(cgpaValue);
        if (Number.isNaN(score)) {
            return { label: "", badgeClass: "bg-light text-secondary", barColor: "bg-secondary" };
        }
        if (score >= 8.5) {
            return {
                label: "Distinction",
                badgeClass: "bg-success bg-opacity-10 text-success",
                barColor: "bg-success",
            };
        }
        if (score >= 7.0) {
            return {
                label: "First Class",
                badgeClass: "bg-primary bg-opacity-10 text-primary",
                barColor: "bg-primary",
            };
        }
        return {
            label: "Standard",
            badgeClass: "bg-warning bg-opacity-10 text-warning",
            barColor: "bg-warning",
        };
    }

    function getAttendanceMeta(attValue) {
        const pct = Number(attValue);
        if (pct >= 85) {
            return { badgeClass: "bg-success bg-opacity-10 text-success", barColor: "bg-success", tag: "" };
        }
        if (pct >= 75) {
            return { badgeClass: "bg-primary bg-opacity-10 text-primary", barColor: "bg-primary", tag: "" };
        }
        return { badgeClass: "bg-danger bg-opacity-10 text-danger", barColor: "bg-danger", tag: " Low" };
    }

    function showToast(message, variant = "primary") {
        const iconMap = {
            success: "bi-check-circle-fill",
            danger: "bi-exclamation-octagon-fill",
            primary: "bi-info-circle-fill",
            warning: "bi-exclamation-triangle-fill",
        };
        const toastEl = document.createElement("div");
        toastEl.className = `toast align-items-center text-bg-${variant} border-0 shadow`;
        toastEl.setAttribute("role", "alert");
        toastEl.setAttribute("aria-live", "assertive");
        toastEl.setAttribute("aria-atomic", "true");
        toastEl.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">
                    <i class="bi ${iconMap[variant] || iconMap.primary} me-2"></i>${escapeHtml(message)}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
            </div>
        `;
        elements.toastContainer.appendChild(toastEl);
        const toast = new bootstrap.Toast(toastEl, { delay: 3500 });
        toastEl.addEventListener("hidden.bs.toast", () => toastEl.remove());
        toast.show();
    }

    function updateDateBadge() {
        const today = new Date().toLocaleDateString(undefined, {
            weekday: "short",
            year: "numeric",
            month: "short",
            day: "numeric",
        });
        elements.currentDateBadge.innerHTML = `<i class="bi bi-calendar3 me-1"></i>${escapeHtml(today)}`;
    }

    function updateCgpaTierPreview() {
        const raw = elements.cgpaInput.value;
        if (raw === "") {
            elements.cgpaTierPreview.textContent = "";
            elements.cgpaTierPreview.className = "badge bg-light text-secondary";
            return;
        }
        const val = Number(raw);
        if (Number.isNaN(val) || val < 0 || val > 10) {
            elements.cgpaTierPreview.textContent = "Invalid";
            elements.cgpaTierPreview.className = "badge bg-danger bg-opacity-10 text-danger";
            return;
        }
        const tier = getCgpaTier(val);
        elements.cgpaTierPreview.textContent = tier.label;
        elements.cgpaTierPreview.className = `badge ${tier.badgeClass}`;
    }

    function setPhotoPreview(imageUrl = null) {
        if (imageUrl) {
            elements.photoPreviewWrap.innerHTML = `<img src="${escapeHtml(imageUrl)}" alt="Student preview">`;
            elements.removePhotoBtn.classList.remove("d-none");
        } else {
            elements.photoPreviewWrap.innerHTML = '<i class="bi bi-person-fill fs-2 text-primary"></i>';
            elements.removePhotoBtn.classList.add("d-none");
        }
    }

    function clearFormErrors() {
        elements.formAlert.classList.add("d-none");
        elements.formAlert.textContent = "";
        elements.photoError.classList.add("d-none");
        elements.photoError.textContent = "";
        FIELD_IDS.forEach((field) => {
            const input = document.getElementById(field);
            const errorBox = document.getElementById(`${field}Error`);
            if (input) input.classList.remove("is-invalid");
            if (errorBox) errorBox.textContent = "";
        });
    }

    function applyFieldErrors(errors = {}, fallbackMessage = "") {
        clearFormErrors();
        const keys = Object.keys(errors);
        if (keys.length === 0 && fallbackMessage) {
            elements.formAlert.textContent = fallbackMessage;
            elements.formAlert.classList.remove("d-none");
            return;
        }

        keys.forEach((field) => {
            if (field === "photo") {
                elements.photoError.textContent = errors.photo;
                elements.photoError.classList.remove("d-none");
                return;
            }
            const input = document.getElementById(field);
            const errorBox = document.getElementById(`${field}Error`);
            if (input && errorBox) {
                input.classList.add("is-invalid");
                errorBox.textContent = errors[field];
            } else {
                elements.formAlert.textContent = errors[field];
                elements.formAlert.classList.remove("d-none");
            }
        });
    }

    function validateClientSide(payload) {
        const errors = {};
        if (!/^[A-Z0-9]{5,20}$/.test(payload.usn)) {
            errors.usn = "USN must be 5-20 alphanumeric characters (e.g., 1MS22CS001).";
        }
        if (!/^[A-Za-z][A-Za-z\s.'-]{1,99}$/.test(payload.full_name)) {
            errors.full_name = "Full name must be 2-100 characters and start with a letter.";
        }
        if (!/^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/.test(payload.email)) {
            errors.email = "Please enter a valid email address.";
        }
        if (!/^\d{10}$/.test(payload.phone)) {
            errors.phone = "Phone number must be exactly 10 digits.";
        }
        if (!/^\d{10}$/.test(payload.guardian_phone)) {
            errors.guardian_phone = "Guardian phone must be exactly 10 digits.";
        }
        if (!payload.department) {
            errors.department = "Please select a department.";
        }
        const sem = Number(payload.semester);
        if (!Number.isInteger(sem) || sem < 1 || sem > 8) {
            errors.semester = "Semester must be between 1 and 8.";
        }
        const cgpa = Number(payload.cgpa);
        if (payload.cgpa === "" || Number.isNaN(cgpa) || cgpa < 0 || cgpa > 10) {
            errors.cgpa = "CGPA must be between 0.00 and 10.00.";
        }
        const att = Number(payload.attendance);
        if (payload.attendance === "" || Number.isNaN(att) || att < 0 || att > 100) {
            errors.attendance = "Attendance must be between 0 and 100.";
        }
        return errors;
    }

    function updateCharts(stats) {
        if (typeof Chart === "undefined" || !stats) return;

        const breakdown = stats.department_breakdown || [];
        const deptLabels = breakdown.length ? breakdown.map((d) => d.department) : ["No Data"];
        const deptCounts = breakdown.length ? breakdown.map((d) => d.count) : [0];

        const deptCtx = document.getElementById("departmentChart");
        if (deptCtx) {
            if (state.departmentChart) {
                state.departmentChart.data.labels = deptLabels;
                state.departmentChart.data.datasets[0].data = deptCounts;
                state.departmentChart.update();
            } else {
                state.departmentChart = new Chart(deptCtx, {
                    type: "bar",
                    data: {
                        labels: deptLabels,
                        datasets: [
                            {
                                label: "Students",
                                data: deptCounts,
                                backgroundColor: "rgba(13, 110, 253, 0.85)",
                                hoverBackgroundColor: "#0a4bb8",
                                borderRadius: 8,
                                maxBarThickness: 44,
                            },
                        ],
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: { legend: { display: false } },
                        scales: {
                            y: { beginAtZero: true, ticks: { precision: 0 }, grid: { color: "#eef2f7" } },
                            x: { grid: { display: false } },
                        },
                    },
                });
            }
        }

        const dist = stats.cgpa_distribution || { distinction: 0, first_class: 0, second_class: 0 };
        const cgpaValues = [dist.distinction || 0, dist.first_class || 0, dist.second_class || 0];
        const cgpaCtx = document.getElementById("cgpaChart");
        if (cgpaCtx) {
            if (state.cgpaChart) {
                state.cgpaChart.data.datasets[0].data = cgpaValues;
                state.cgpaChart.update();
            } else {
                state.cgpaChart = new Chart(cgpaCtx, {
                    type: "doughnut",
                    data: {
                        labels: ["Distinction (8.5+)", "First Class (7.0-8.49)", "Standard (<7.0)"],
                        datasets: [
                            {
                                data: cgpaValues,
                                backgroundColor: ["#198754", "#0d6efd", "#ffc107"],
                                borderWidth: 2,
                                borderColor: "#ffffff",
                            },
                        ],
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        cutout: "66%",
                        plugins: {
                            legend: { position: "bottom", labels: { boxWidth: 12, padding: 14 } },
                        },
                    },
                });
            }
        }
    }

    function updateStatsCards(stats) {
        if (!stats) return;
        const total = Number(stats.total_students ?? 0);
        const depts = Number(stats.total_departments ?? 0);
        const honors = Number(stats.honors_students ?? 0);
        const avgCgpa = Number(stats.average_cgpa ?? 0);
        const avgAttendance = Number(stats.average_attendance ?? 0);
        const lowCount = Number(stats.low_attendance_count ?? 0);
        const honorsPct = total > 0 ? Math.round((honors / total) * 100) : 0;

        elements.statTotalStudents.textContent = total;
        elements.statDeptSummary.textContent = `Across ${depts} department${depts === 1 ? "" : "s"}`;
        elements.activeDeptBadge.textContent = `${depts} Branch${depts === 1 ? "" : "es"}`;

        elements.statAvgAttendance.textContent = `${avgAttendance.toFixed(1)}%`;
        elements.avgAttendanceBar.style.width = `${Math.min(100, Math.max(0, avgAttendance))}%`;
        elements.statLowAttendanceNote.textContent =
            lowCount > 0 ? `${lowCount} student${lowCount === 1 ? "" : "s"} below 75%` : "All students on track";
        elements.statLowAttendanceNote.className = lowCount > 0 ? "small text-danger fw-medium" : "small text-success fw-medium";

        if (lowCount > 0) {
            elements.lowAttendanceBadgeText.textContent = `${lowCount} Low Attendance`;
            elements.lowAttendanceAlertBtn.classList.remove("d-none");
        } else {
            elements.lowAttendanceAlertBtn.classList.add("d-none");
        }

        elements.statAvgCgpa.textContent = avgCgpa.toFixed(2);
        elements.avgCgpaBar.style.width = `${Math.min(100, Math.max(0, avgCgpa * 10))}%`;
        elements.statHonors.textContent = honors;
        elements.statHonorsPct.textContent = `${honorsPct}% of total students`;

        const topDept = (stats.department_breakdown || [])[0];
        elements.statTopDept.textContent = topDept
            ? `Largest: ${topDept.department} (${topDept.count})`
            : "Largest branch: -";

        const dist = stats.cgpa_distribution || {};
        elements.tierDistinction.textContent = dist.distinction ?? honors;
        elements.tierFirstClass.textContent = dist.first_class ?? 0;
        elements.tierSecondClass.textContent = dist.second_class ?? 0;

        const leader = stats.top_student;
        if (leader) {
            elements.spotlightName.textContent = leader.full_name;
            elements.spotlightMeta.textContent = `${leader.usn} • ${leader.department} • Sem ${leader.semester} • ${Number(leader.attendance).toFixed(0)}% Att.`;
            elements.spotlightCgpa.textContent = `${Number(leader.cgpa).toFixed(2)} CGPA`;
            elements.spotlightAvatar.innerHTML = renderAvatarContent(leader.photo_url, leader.full_name);
        } else {
            elements.spotlightName.textContent = "No students yet";
            elements.spotlightMeta.textContent = "Register a student to see academic leader";
            elements.spotlightCgpa.textContent = "-- CGPA";
            elements.spotlightAvatar.textContent = "--";
        }

        updateCharts(stats);
    }

    function renderPagination(totalItems) {
        if (totalItems === 0) {
            elements.paginationFooter.classList.add("d-none");
            elements.paginationControls.innerHTML = "";
            return;
        }

        elements.paginationFooter.classList.remove("d-none");
        const totalPages = Math.max(1, Math.ceil(totalItems / state.pageSize));
        if (state.currentPage > totalPages) state.currentPage = totalPages;

        const startIdx = (state.currentPage - 1) * state.pageSize + 1;
        const endIdx = Math.min(totalItems, state.currentPage * state.pageSize);
        elements.pageRangeLabel.textContent = `Showing ${startIdx}–${endIdx} of ${totalItems}`;

        const items = [
            `<li class="page-item ${state.currentPage === 1 ? "disabled" : ""}">
                <button class="page-link" type="button" data-page="${state.currentPage - 1}" aria-label="Previous">
                    <i class="bi bi-chevron-left"></i>
                </button>
            </li>`,
        ];

        for (let page = 1; page <= totalPages; page += 1) {
            items.push(
                `<li class="page-item ${page === state.currentPage ? "active" : ""}">
                    <button class="page-link" type="button" data-page="${page}">${page}</button>
                </li>`
            );
        }

        items.push(
            `<li class="page-item ${state.currentPage === totalPages ? "disabled" : ""}">
                <button class="page-link" type="button" data-page="${state.currentPage + 1}" aria-label="Next">
                    <i class="bi bi-chevron-right"></i>
                </button>
            </li>`
        );

        elements.paginationControls.innerHTML = items.join("");
    }

    function renderStudentsTable(students) {
        state.students = students;
        elements.recordsCountLabel.textContent = `Showing ${students.length} student${students.length === 1 ? "" : "s"}`;

        if (students.length === 0) {
            elements.tableWrapper.classList.add("d-none");
            elements.emptyState.classList.remove("d-none");
            elements.paginationFooter.classList.add("d-none");
            elements.tableBody.innerHTML = "";
            return;
        }

        elements.emptyState.classList.add("d-none");
        elements.tableWrapper.classList.remove("d-none");
        renderPagination(students.length);

        const start = (state.currentPage - 1) * state.pageSize;
        const pageRows = students.slice(start, start + state.pageSize);

        elements.tableBody.innerHTML = pageRows
            .map((student) => {
                const cgpaVal = Number(student.cgpa).toFixed(2);
                const tier = getCgpaTier(student.cgpa);
                const cgpaBarWidth = Math.min(100, Math.max(0, Number(student.cgpa) * 10));

                const attVal = Number(student.attendance ?? 85);
                const attMeta = getAttendanceMeta(attVal);
                const attWidth = Math.min(100, Math.max(0, attVal));

                return `
                    <tr>
                        <td class="ps-4">
                            <div class="d-flex align-items-center gap-3">
                                <span class="student-avatar">${renderAvatarContent(student.photo_url, student.full_name)}</span>
                                <div>
                                    <button type="button" class="student-name-btn view-btn" data-id="${student.id}">
                                        ${escapeHtml(student.full_name)}
                                    </button>
                                    <div class="small text-muted">${escapeHtml(student.email)}</div>
                                </div>
                            </div>
                        </td>
                        <td><span class="usn-badge">${escapeHtml(student.usn)}</span></td>
                        <td><span class="dept-badge">${escapeHtml(student.department)}</span></td>
                        <td><span class="sem-badge">Sem ${escapeHtml(student.semester)}</span></td>
                        <td>
                            <div class="d-flex align-items-center gap-2">
                                <span class="cgpa-pill ${tier.badgeClass}">${escapeHtml(cgpaVal)}</span>
                                <div class="cgpa-mini-bar d-none d-lg-block">
                                    <div class="${tier.barColor}" style="width: ${cgpaBarWidth}%; height: 100%;"></div>
                                </div>
                            </div>
                        </td>
                        <td>
                            <div class="d-flex align-items-center gap-2">
                                <span class="cgpa-pill ${attMeta.badgeClass}">${escapeHtml(attVal.toFixed(0))}%${attMeta.tag}</span>
                                <div class="cgpa-mini-bar d-none d-lg-block">
                                    <div class="${attMeta.barColor}" style="width: ${attWidth}%; height: 100%;"></div>
                                </div>
                            </div>
                        </td>
                        <td class="text-secondary">${escapeHtml(student.phone)}</td>
                        <td class="text-end pe-4">
                            <div class="btn-group btn-group-sm" role="group" aria-label="Student actions">
                                <button type="button" class="btn btn-outline-secondary view-btn" data-id="${student.id}" title="View profile">
                                    <i class="bi bi-eye"></i>
                                </button>
                                <button type="button" class="btn btn-outline-info attendance-btn" data-id="${student.id}" title="Update attendance">
                                    <i class="bi bi-calendar2-check"></i>
                                </button>
                                <button type="button" class="btn btn-outline-primary edit-btn" data-id="${student.id}" title="Edit student">
                                    <i class="bi bi-pencil-square"></i>
                                </button>
                                <button type="button" class="btn btn-outline-danger delete-btn" data-id="${student.id}" title="Delete student">
                                    <i class="bi bi-trash3"></i>
                                </button>
                            </div>
                        </td>
                    </tr>
                `;
            })
            .join("");
    }

    function buildFilterParams() {
        const params = new URLSearchParams();
        const query = elements.searchInput.value.trim();
        const dept = elements.departmentFilter.value;
        const sem = elements.semesterFilter.value;
        const att = elements.attendanceFilter.value;
        const sort = elements.sortSelect.value;

        if (query) params.set("q", query);
        if (dept && dept !== "ALL") params.set("department", dept);
        if (sem && sem !== "ALL") params.set("semester", sem);
        if (att && att !== "ALL") params.set("attendance", att);
        if (sort) params.set("sort", sort);
        return params;
    }

    async function checkHealth() {
        try {
            const res = await fetch("/health");
            const data = await res.json();
            if (res.ok && data.status === "healthy") {
                elements.healthBadge.innerHTML = '<span class="status-dot bg-success"></span>DB Connected';
            } else {
                elements.healthBadge.innerHTML = '<span class="status-dot bg-danger"></span>DB Offline';
            }
        } catch {
            elements.healthBadge.innerHTML = '<span class="status-dot bg-danger"></span>Service Error';
        }
    }

    async function fetchStudents(resetPage = false) {
        if (resetPage) state.currentPage = 1;

        const params = buildFilterParams();
        elements.tableLoading.classList.remove("d-none");
        elements.tableWrapper.classList.add("d-none");
        elements.emptyState.classList.add("d-none");

        try {
            const url = `/api/students${params.toString() ? `?${params.toString()}` : ""}`;
            const response = await apiFetch(url);
            const data = await response.json();
            if (!response.ok) {
                throw new Error(data.error || "Failed to load student records.");
            }
            updateStatsCards(data.stats);
            renderStudentsTable(data.students || []);
        } catch (err) {
            showToast(err.message || "Unable to fetch students.", "danger");
            renderStudentsTable([]);
        } finally {
            elements.tableLoading.classList.add("d-none");
        }
    }

    function exportStudentsCsv() {
        const params = buildFilterParams();
        const url = `/api/students/export${params.toString() ? `?${params.toString()}` : ""}`;
        window.location.href = url;
        showToast("Downloading student CSV report...", "primary");
    }

    function openAddModal() {
        clearFormErrors();
        elements.studentForm.reset();
        elements.studentId.value = "";
        elements.removePhotoFlag.value = "false";
        elements.photoInput.value = "";
        document.getElementById("attendance").value = "85";
        setPhotoPreview(null);
        updateCgpaTierPreview();
        elements.studentModalLabel.innerHTML = '<i class="bi bi-person-plus-fill me-2"></i>Add New Student';
        elements.saveStudentBtnLabel.textContent = "Save Student";
        studentModal.show();
    }

    function openEditModal(student) {
        clearFormErrors();
        elements.studentId.value = student.id;
        elements.removePhotoFlag.value = "false";
        elements.photoInput.value = "";
        document.getElementById("usn").value = student.usn;
        document.getElementById("full_name").value = student.full_name;
        document.getElementById("email").value = student.email;
        document.getElementById("phone").value = student.phone;
        document.getElementById("guardian_phone").value = student.guardian_phone || student.phone;
        document.getElementById("department").value = student.department;
        document.getElementById("semester").value = String(student.semester);
        document.getElementById("cgpa").value = Number(student.cgpa).toFixed(2);
        document.getElementById("attendance").value = Number(student.attendance ?? 85).toFixed(2);
        setPhotoPreview(student.photo_url);
        updateCgpaTierPreview();
        elements.studentModalLabel.innerHTML = '<i class="bi bi-pencil-square me-2"></i>Update Student Details';
        elements.saveStudentBtnLabel.textContent = "Update Student";
        studentModal.show();
    }

    function openProfileModal(student) {
        state.activeProfileStudent = student;
        const tier = getCgpaTier(student.cgpa);
        const attMeta = getAttendanceMeta(student.attendance ?? 85);
        elements.profileAvatar.innerHTML = renderAvatarContent(student.photo_url, student.full_name);
        elements.profileName.textContent = student.full_name;
        elements.profileUsn.textContent = student.usn;
        elements.profileTierBadge.textContent = tier.label;
        elements.profileTierBadge.className = `badge rounded-pill ${tier.badgeClass}`;
        elements.profileDept.textContent = student.department;
        elements.profileSemester.textContent = `Semester ${student.semester}`;
        elements.profileCgpa.textContent = `${Number(student.cgpa).toFixed(2)} / 10.00`;
        elements.profileAttendance.textContent = `${Number(student.attendance ?? 85).toFixed(1)}%`;
        elements.profileAttendance.className = `fs-5 ${attMeta.badgeClass.includes("danger") ? "text-danger" : "text-success"}`;
        elements.profilePhone.textContent = student.phone;
        elements.profileGuardianPhone.textContent = student.guardian_phone || student.phone;
        elements.profileEmail.textContent = student.email;
        elements.profileAttendanceHistory.textContent = "Loading logs...";
        viewStudentModal.show();

        apiFetch(`/api/students/${student.id}/attendance-history`)
            .then((res) => res.json())
            .then((data) => {
                const logs = data.history || [];
                if (logs.length === 0) {
                    elements.profileAttendanceHistory.textContent = "No daily logs recorded yet.";
                    return;
                }
                elements.profileAttendanceHistory.innerHTML = logs
                    .map((entry) => {
                        const cls = entry.status === "Present"
                            ? "bg-success bg-opacity-10 text-success"
                            : "bg-danger bg-opacity-10 text-danger";
                        return `<span class="badge ${cls} px-2 py-1 rounded-pill">${escapeHtml(entry.date)}: ${escapeHtml(entry.status)}</span>`;
                    })
                    .join("");
            })
            .catch(() => {
                elements.profileAttendanceHistory.textContent = "Unable to load daily logs.";
            });
    }

    function renderDailyRegisterRows(students) {
        elements.registerSummaryLabel.textContent = `${students.length} student${students.length === 1 ? "" : "s"} listed`;
        if (students.length === 0) {
            elements.registerList.innerHTML = '<div class="p-4 text-center text-muted">No students found for this filter.</div>';
            return;
        }
        elements.registerList.innerHTML = students
            .map((student) => {
                const isAbsent = student.status === "Absent";
                return `
                    <div class="list-group-item d-flex flex-wrap align-items-center justify-content-between gap-2 py-2 px-3" data-student-id="${student.id}">
                        <div class="d-flex align-items-center gap-3">
                            <span class="student-avatar">${renderAvatarContent(student.photo_url, student.full_name)}</span>
                            <div>
                                <div class="fw-semibold text-dark">${escapeHtml(student.full_name)}</div>
                                <small class="text-muted">${escapeHtml(student.usn)} • ${escapeHtml(student.department)} • Overall ${Number(student.attendance).toFixed(0)}%</small>
                            </div>
                        </div>
                        <div class="btn-group btn-group-sm" role="group" aria-label="Attendance status">
                            <input type="radio" class="btn-check register-status-radio" name="reg_${student.id}" id="pres_${student.id}" value="Present" ${!isAbsent ? "checked" : ""}>
                            <label class="btn btn-outline-success fw-semibold" for="pres_${student.id}">Present</label>
                            <input type="radio" class="btn-check register-status-radio" name="reg_${student.id}" id="abs_${student.id}" value="Absent" ${isAbsent ? "checked" : ""}>
                            <label class="btn btn-outline-danger fw-semibold" for="abs_${student.id}">Absent</label>
                        </div>
                    </div>
                `;
            })
            .join("");
    }

    async function loadDailyRegister() {
        const selectedDate = elements.registerDate.value || new Date().toISOString().slice(0, 10);
        const selectedDept = elements.registerDept.value || "ALL";
        elements.registerList.innerHTML = '<div class="p-4 text-center text-muted">Loading register...</div>';

        try {
            const params = new URLSearchParams({ date: selectedDate, department: selectedDept });
            const res = await apiFetch(`/api/attendance?${params.toString()}`);
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || "Failed to load attendance register.");
            renderDailyRegisterRows(data.students || []);
        } catch (err) {
            elements.registerList.innerHTML = `<div class="p-4 text-center text-danger">${escapeHtml(err.message)}</div>`;
        }
    }

    function syncOverridePhoneUI(phone) {
        const val = phone || "";
        elements.overridePhoneInput.value = val;
        elements.registerOverridePhoneInput.value = val;
        if (val) {
            elements.overridePhoneStatusText.textContent = `Active: All absent messages will be sent to ${val}.`;
            elements.overridePhoneStatusText.className = "text-primary fw-medium d-block mt-1";
            elements.registerAlertTargetHint.textContent = `All absent alerts will be sent to: ${val}`;
            elements.registerAlertTargetHint.className = "text-primary fw-semibold d-block";
        } else {
            elements.overridePhoneStatusText.textContent = "Currently using each student's individual Parent/Guardian phone.";
            elements.overridePhoneStatusText.className = "text-muted d-block mt-1";
            elements.registerAlertTargetHint.textContent = "Using each student's Parent Phone (or enter 1 number here)";
            elements.registerAlertTargetHint.className = "text-muted d-block";
        }
    }

    async function saveOverridePhone(phoneValue) {
        try {
            const res = await apiFetch("/api/settings/alert-phone", {
                method: "PUT",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ override_phone: phoneValue }),
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || "Failed to save parent alert phone.");
            syncOverridePhoneUI(data.override_phone);
            showToast(data.message || "Parent alert phone updated.", "success");
        } catch (err) {
            showToast(err.message || "Invalid phone number.", "danger");
        }
    }

    function openDailyAttendanceModal() {
        if (!elements.registerDate.value) {
            elements.registerDate.value = new Date().toISOString().slice(0, 10);
        }
        dailyAttendanceModal.show();
        loadNotifications(false);
        loadDailyRegister();
    }

    async function handleSaveDailyRegister() {
        const rows = Array.from(elements.registerList.querySelectorAll("[data-student-id]"));
        if (rows.length === 0) {
            showToast("No students in register to save.", "warning");
            return;
        }

        const records = rows.map((row) => {
            const studentId = Number(row.dataset.studentId);
            const checked = row.querySelector("input.register-status-radio:checked");
            return { student_id: studentId, status: checked ? checked.value : "Present" };
        });

        elements.saveDailyRegisterBtn.disabled = true;
        try {
            const res = await apiFetch("/api/attendance/bulk", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ date: elements.registerDate.value, records }),
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || "Failed to save daily attendance.");
            dailyAttendanceModal.hide();
            showToast(data.message || "Daily attendance saved.", "success");
            await Promise.all([fetchStudents(), loadNotifications(false)]);
        } catch (err) {
            showToast(err.message || "Unable to save daily attendance.", "danger");
        } finally {
            elements.saveDailyRegisterBtn.disabled = false;
        }
    }

    async function loadNotifications(renderList = true) {
        try {
            const res = await apiFetch("/api/notifications");
            const data = await res.json();
            if (!res.ok) throw new Error(data.error || "Failed to load notifications.");

            const logs = data.notifications || [];
            elements.alertsBadgeCount.textContent = data.count ?? logs.length;
            syncOverridePhoneUI(data.override_phone || "");

            if (!renderList) return;

            const isLive = data.provider === "twilio";
            elements.smsProviderBadge.textContent = isLive
                ? "SMS Gateway: Twilio Live SMS"
                : "SMS Gateway: Built-in Simulated SMS (Configure Twilio in .env for real SMS)";

            if (logs.length === 0) {
                elements.notificationsList.innerHTML =
                    '<div class="p-4 text-center text-muted">No absent SMS alerts sent yet. Mark a student Absent in Take Attendance to test.</div>';
                return;
            }

            elements.notificationsList.innerHTML = logs
                .map((item) => {
                    const statusBadge = item.status === "Sent"
                        ? "bg-success bg-opacity-10 text-success"
                        : "bg-danger bg-opacity-10 text-danger";
                    const providerLabel = item.provider === "twilio" ? "Twilio SMS" : "Simulated SMS";
                    return `
                        <div class="list-group-item py-3 px-3">
                            <div class="d-flex flex-wrap align-items-center justify-content-between gap-2 mb-1">
                                <div class="fw-semibold text-dark">
                                    ${escapeHtml(item.student_name)} <span class="text-muted small">(${escapeHtml(item.usn)})</span>
                                </div>
                                <div class="d-flex align-items-center gap-2">
                                    <span class="badge bg-light text-secondary border">${escapeHtml(providerLabel)}</span>
                                    <span class="badge ${statusBadge} rounded-pill">${escapeHtml(item.status)}</span>
                                </div>
                            </div>
                            <div class="small text-primary fw-medium mb-1">
                                <i class="bi bi-telephone-outbound-fill me-1"></i>Guardian: ${escapeHtml(item.guardian_phone)}
                                &bull; Date: ${escapeHtml(item.attendance_date)}
                            </div>
                            <div class="small text-secondary bg-light rounded-2 p-2 border">${escapeHtml(item.message)}</div>
                            ${item.error_detail ? `<div class="small text-danger mt-1"><i class="bi bi-exclamation-circle me-1"></i>${escapeHtml(item.error_detail)}</div>` : ""}
                        </div>
                    `;
                })
                .join("");
        } catch (err) {
            if (renderList) {
                elements.notificationsList.innerHTML = `<div class="p-4 text-center text-danger">${escapeHtml(err.message)}</div>`;
            }
        }
    }

    function syncAttendanceModalDisplay(value) {
        const clamped = Math.min(100, Math.max(0, Number(value) || 0));
        const meta = getAttendanceMeta(clamped);
        elements.attendanceSlider.value = clamped;
        elements.attendanceQuickInput.value = clamped.toFixed(2);
        elements.attendanceLiveBadge.textContent = `${clamped.toFixed(1)}%${meta.tag}`;
        elements.attendanceLiveBadge.className = `badge fs-6 px-3 py-2 rounded-pill ${meta.badgeClass}`;
    }

    function openAttendanceModal(student) {
        elements.attendanceStudentId.value = student.id;
        elements.attendanceStudentName.textContent = student.full_name;
        elements.attendanceStudentUsn.textContent = `${student.usn} • ${student.department}`;
        syncAttendanceModalDisplay(student.attendance ?? 85);
        attendanceModal.show();
    }

    function openDeleteModal(student) {
        state.deleteTargetId = student.id;
        elements.deleteStudentSummary.textContent = `${student.full_name} (${student.usn})`;
        deleteModal.show();
    }

    function handlePhotoSelection() {
        elements.photoError.classList.add("d-none");
        elements.photoError.textContent = "";
        const file = elements.photoInput.files[0];
        if (!file) return;

        if (!["image/png", "image/jpeg", "image/webp", "image/gif"].includes(file.type)) {
            elements.photoInput.value = "";
            elements.photoError.textContent = "Please choose a PNG, JPG, WEBP, or GIF image.";
            elements.photoError.classList.remove("d-none");
            return;
        }
        if (file.size > MAX_PHOTO_BYTES) {
            elements.photoInput.value = "";
            elements.photoError.textContent = "Image exceeds the 2 MB size limit.";
            elements.photoError.classList.remove("d-none");
            return;
        }

        elements.removePhotoFlag.value = "false";
        const reader = new FileReader();
        reader.onload = (e) => setPhotoPreview(e.target.result);
        reader.readAsDataURL(file);
    }

    async function handleStudentSubmit(event) {
        event.preventDefault();
        clearFormErrors();

        const studentId = elements.studentId.value.trim();
        const payload = {
            usn: document.getElementById("usn").value.trim().toUpperCase(),
            full_name: document.getElementById("full_name").value.trim(),
            email: document.getElementById("email").value.trim().toLowerCase(),
            phone: document.getElementById("phone").value.replace(/[\s\-()+]/g, "").trim(),
            guardian_phone: document.getElementById("guardian_phone").value.replace(/[\s\-()+]/g, "").trim(),
            department: document.getElementById("department").value.trim().toUpperCase(),
            semester: document.getElementById("semester").value,
            cgpa: document.getElementById("cgpa").value,
            attendance: document.getElementById("attendance").value,
        };

        const clientErrors = validateClientSide(payload);
        if (Object.keys(clientErrors).length > 0) {
            applyFieldErrors(clientErrors);
            return;
        }

        const formData = new FormData();
        Object.entries(payload).forEach(([key, val]) => formData.append(key, val));
        formData.append("remove_photo", elements.removePhotoFlag.value);
        if (elements.photoInput.files[0]) {
            formData.append("photo", elements.photoInput.files[0]);
        }

        const isEdit = Boolean(studentId);
        const endpoint = isEdit ? `/api/students/${studentId}` : "/api/students";
        const method = isEdit ? "PUT" : "POST";

        elements.saveStudentBtn.disabled = true;
        elements.saveSpinner.classList.remove("d-none");

        try {
            const response = await apiFetch(endpoint, { method, body: formData });
            const data = await response.json();

            if (!response.ok) {
                applyFieldErrors(data.errors || {}, data.error || "Unable to save student.");
                return;
            }

            studentModal.hide();
            showToast(data.message || "Student saved successfully.", "success");
            await fetchStudents(!isEdit);
        } catch (err) {
            applyFieldErrors({}, err.message || "Network error occurred while saving.");
        } finally {
            elements.saveStudentBtn.disabled = false;
            elements.saveSpinner.classList.add("d-none");
        }
    }

    async function handleAttendanceSubmit(event) {
        event.preventDefault();
        const studentId = elements.attendanceStudentId.value;
        const attendanceVal = Number(elements.attendanceQuickInput.value);
        if (!studentId || Number.isNaN(attendanceVal) || attendanceVal < 0 || attendanceVal > 100) {
            showToast("Attendance must be between 0 and 100.", "danger");
            return;
        }

        elements.saveAttendanceBtn.disabled = true;
        try {
            const response = await apiFetch(`/api/students/${studentId}/attendance`, {
                method: "PATCH",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ attendance: attendanceVal }),
            });
            const data = await response.json();
            if (!response.ok) {
                throw new Error(data.error || "Failed to update attendance.");
            }
            attendanceModal.hide();
            showToast("Attendance updated successfully.", "success");
            await fetchStudents();
        } catch (err) {
            showToast(err.message || "Unable to update attendance.", "danger");
        } finally {
            elements.saveAttendanceBtn.disabled = false;
        }
    }

    async function handleConfirmDelete() {
        if (!state.deleteTargetId) return;
        elements.confirmDeleteBtn.disabled = true;

        try {
            const response = await apiFetch(`/api/students/${state.deleteTargetId}`, {
                method: "DELETE",
            });
            const data = await response.json();
            if (!response.ok) {
                throw new Error(data.error || "Failed to delete student.");
            }
            deleteModal.hide();
            showToast(data.message || "Student deleted successfully.", "success");
            await fetchStudents();
        } catch (err) {
            showToast(err.message || "Unable to delete student.", "danger");
        } finally {
            elements.confirmDeleteBtn.disabled = false;
            state.deleteTargetId = null;
        }
    }

    function bindEvents() {
        document.getElementById("openAddStudentBtn").addEventListener("click", openAddModal);
        document.getElementById("heroAddBtn").addEventListener("click", openAddModal);
        document.getElementById("emptyAddBtn").addEventListener("click", openAddModal);

        document.getElementById("openDailyAttendanceBtn").addEventListener("click", openDailyAttendanceModal);
        document.getElementById("heroAttendanceBtn").addEventListener("click", openDailyAttendanceModal);
        document.getElementById("openNotificationsBtn").addEventListener("click", () => {
            notificationsModal.show();
            loadNotifications(true);
        });
        document.getElementById("refreshNotificationsBtn").addEventListener("click", () => loadNotifications(true));
        document.getElementById("saveOverridePhoneBtn").addEventListener("click", () => {
            saveOverridePhone(elements.overridePhoneInput.value);
        });
        document.getElementById("clearOverridePhoneBtn").addEventListener("click", () => saveOverridePhone(""));
        document.getElementById("registerSavePhoneBtn").addEventListener("click", () => {
            saveOverridePhone(elements.registerOverridePhoneInput.value);
        });
        document.getElementById("registerClearPhoneBtn").addEventListener("click", () => saveOverridePhone(""));
        elements.registerDate.addEventListener("change", loadDailyRegister);
        elements.registerDept.addEventListener("change", loadDailyRegister);
        elements.markAllPresentBtn.addEventListener("click", () => {
            elements.registerList.querySelectorAll('input[value="Present"]').forEach((el) => { el.checked = true; });
        });
        elements.markAllAbsentBtn.addEventListener("click", () => {
            elements.registerList.querySelectorAll('input[value="Absent"]').forEach((el) => { el.checked = true; });
        });
        elements.saveDailyRegisterBtn.addEventListener("click", handleSaveDailyRegister);

        document.getElementById("navExportBtn").addEventListener("click", exportStudentsCsv);
        document.getElementById("heroExportBtn").addEventListener("click", exportStudentsCsv);
        document.getElementById("tableExportBtn").addEventListener("click", exportStudentsCsv);

        elements.photoInput.addEventListener("change", handlePhotoSelection);
        elements.removePhotoBtn.addEventListener("click", () => {
            elements.photoInput.value = "";
            elements.removePhotoFlag.value = "true";
            setPhotoPreview(null);
        });

        elements.studentForm.addEventListener("submit", handleStudentSubmit);
        elements.attendanceForm.addEventListener("submit", handleAttendanceSubmit);
        elements.confirmDeleteBtn.addEventListener("click", handleConfirmDelete);
        elements.cgpaInput.addEventListener("input", updateCgpaTierPreview);

        elements.attendanceSlider.addEventListener("input", (e) => syncAttendanceModalDisplay(e.target.value));
        elements.attendanceQuickInput.addEventListener("input", (e) => {
            if (e.target.value !== "") syncAttendanceModalDisplay(e.target.value);
        });
        document.querySelectorAll(".att-step-btn").forEach((btn) => {
            btn.addEventListener("click", () => {
                const current = Number(elements.attendanceQuickInput.value) || 0;
                syncAttendanceModalDisplay(current + Number(btn.dataset.delta));
            });
        });

        elements.lowAttendanceAlertBtn.addEventListener("click", () => {
            elements.attendanceFilter.value = "low";
            fetchStudents(true);
        });

        elements.searchForm.addEventListener("submit", (e) => {
            e.preventDefault();
            fetchStudents(true);
        });

        elements.searchInput.addEventListener("input", () => {
            clearTimeout(state.searchTimer);
            state.searchTimer = setTimeout(() => fetchStudents(true), 250);
        });

        elements.departmentFilter.addEventListener("change", () => fetchStudents(true));
        elements.semesterFilter.addEventListener("change", () => fetchStudents(true));
        elements.attendanceFilter.addEventListener("change", () => fetchStudents(true));
        elements.sortSelect.addEventListener("change", () => fetchStudents(true));

        elements.clearSearchBtn.addEventListener("click", () => {
            elements.searchInput.value = "";
            elements.departmentFilter.value = "ALL";
            elements.semesterFilter.value = "ALL";
            elements.attendanceFilter.value = "ALL";
            elements.sortSelect.value = "newest";
            fetchStudents(true);
        });

        elements.pageSizeSelect.addEventListener("change", () => {
            state.pageSize = Number(elements.pageSizeSelect.value) || 5;
            state.currentPage = 1;
            renderStudentsTable(state.students);
        });

        elements.paginationControls.addEventListener("click", (event) => {
            const btn = event.target.closest("button[data-page]");
            if (!btn || btn.closest(".disabled")) return;
            state.currentPage = Number(btn.dataset.page);
            renderStudentsTable(state.students);
        });

        elements.profileEditBtn.addEventListener("click", () => {
            if (!state.activeProfileStudent) return;
            viewStudentModal.hide();
            openEditModal(state.activeProfileStudent);
        });

        elements.profileAttendanceBtn.addEventListener("click", () => {
            if (!state.activeProfileStudent) return;
            viewStudentModal.hide();
            openAttendanceModal(state.activeProfileStudent);
        });

        elements.profileDeleteBtn.addEventListener("click", () => {
            if (!state.activeProfileStudent) return;
            viewStudentModal.hide();
            openDeleteModal(state.activeProfileStudent);
        });

        elements.tableBody.addEventListener("click", (event) => {
            const viewBtn = event.target.closest(".view-btn");
            if (viewBtn) {
                const student = state.students.find((s) => s.id === Number(viewBtn.dataset.id));
                if (student) openProfileModal(student);
                return;
            }

            const attendanceBtn = event.target.closest(".attendance-btn");
            if (attendanceBtn) {
                const student = state.students.find((s) => s.id === Number(attendanceBtn.dataset.id));
                if (student) openAttendanceModal(student);
                return;
            }

            const editBtn = event.target.closest(".edit-btn");
            if (editBtn) {
                const student = state.students.find((s) => s.id === Number(editBtn.dataset.id));
                if (student) openEditModal(student);
                return;
            }

            const deleteBtn = event.target.closest(".delete-btn");
            if (deleteBtn) {
                const student = state.students.find((s) => s.id === Number(deleteBtn.dataset.id));
                if (student) openDeleteModal(student);
            }
        });
    }

    document.addEventListener("DOMContentLoaded", () => {
        updateDateBadge();
        bindEvents();
        checkHealth();
        fetchStudents();
        loadNotifications(false);
    });
})();
