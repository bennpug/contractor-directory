// Contractor Directory front end.
// The table runs in DataTables "server-side" mode: every page, sort and search
// is a request to /api/contractors, which answers with a SQL query.

class ContractorTable {
    constructor() {
        this.categorySelect = $('#categorySelect');
        this.countySelect = $('#countySelect');

        this.table = $('#contractorTable').DataTable({
            serverSide: true,
            processing: true,
            pageLength: 25,
            lengthMenu: [10, 25, 50, 100],
            searchDelay: 300,
            language: { search: 'Search name or description:' },
            ajax: {
                url: '/api/contractors',
                data: (params) => {
                    params.category = this.categorySelect.val();
                    params.county = this.countySelect.val();
                },
            },
            columns: [
                { data: 'name' },
                { data: 'website', render: (d, type) => type === 'display' && d
                        ? `<a href="https://${escapeHtml(d)}" target="_blank" rel="noopener">${escapeHtml(d)}</a>` : escapeHtml(d) },
                { data: 'phone', orderable: false, className: 'nowrap' },
                { data: 'address' },
                { data: 'description' },
                { data: 'counties', className: 'counties-toggle', render: (d, type) => {
                        if (type !== 'display') return d;
                        const n = d ? d.split(',').length : 0;
                        return n ? `&#9656; ${n} ${n === 1 ? 'county' : 'counties'}` : '—';
                    } },
                { data: 'category' },
            ],
        });

        this.eventListeners();
        this.loadDropdowns();
    }

    eventListeners() {
        this.categorySelect.on('change', () => this.table.draw());
        this.countySelect.on('change', () => this.table.draw());
        $('#clearButton').on('click', () => this.clearAll());

        // Collapsible "counties served" detail row
        $('#contractorTable tbody').on('click', 'td.counties-toggle', (e) => {
            const row = this.table.row($(e.currentTarget).closest('tr'));
            if (row.child.isShown()) {
                row.child.hide();
            } else {
                const list = row.data().counties.split(',').map(c => `<li>${escapeHtml(c.trim())}</li>`).join('');
                row.child(`<div class="county-list"><strong>Counties served:</strong><ul>${list}</ul></div>`).show();
            }
        });
    }

    async loadDropdowns() {
        const [categories, counties] = await Promise.all([
            fetch('/api/categories').then(r => r.json()),
            fetch('/api/counties').then(r => r.json()),
        ]);
        fillSelect(this.categorySelect, 'All categories', categories);
        fillSelect(this.countySelect, 'All counties', counties);
    }

    clearAll() {
        this.categorySelect.val('');
        this.countySelect.val('');
        this.table.search('').draw();
    }

    refresh() {
        this.table.draw(false);
        this.loadDropdowns();
    }
}

class UploadPanel {
    constructor(onUploaded) {
        this.onUploaded = onUploaded;
        this.status = $('#uploadStatus');
        $('#uploadForm').on('submit', (e) => this.submit(e));
        this.loadLog();
    }

    async submit(event) {
        event.preventDefault();
        const file = $('#fileInput')[0].files[0];
        if (!file) return;

        const form = new FormData();
        form.append('file', file);
        form.append('lastModified', String(file.lastModified));
        this.status.removeClass('success error').text('Uploading…');

        const response = await fetch('/upload', { method: 'POST', body: form });
        const result = await response.json();
        this.status.addClass(result.status).text(result.message);
        if (result.status === 'success') this.onUploaded();
        this.loadLog();
    }

    async loadLog() {
        const rows = await fetch('/api/uploads').then(r => r.json());
        const body = $('#uploadLog tbody').empty();
        for (const r of rows) {
            body.append(`<tr class="${r.status}">
                <td>${escapeHtml(r.uploaded_at)}</td><td>${escapeHtml(r.file_name)}</td>
                <td>${(r.file_size_bytes / 1024).toFixed(1)} KB</td><td>${escapeHtml(r.file_modified || '—')}</td>
                <td>${r.records_loaded}</td><td>${r.records_skipped}</td>
                <td>${escapeHtml(r.status)}</td><td>${escapeHtml(r.message || '')}</td></tr>`);
        }
    }
}

function fillSelect(select, allLabel, items) {
    const current = select.val();
    select.empty().append(`<option value="">${allLabel}</option>`);
    for (const item of items) {
        select.append($('<option>').val(item.name).text(`${item.name} (${item.count})`));
    }
    select.val(current);
}

function escapeHtml(value) {
    return String(value ?? '').replace(/[&<>"']/g, ch => (
        { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
}

$(() => {
    const table = new ContractorTable();
    new UploadPanel(() => table.refresh());
});
