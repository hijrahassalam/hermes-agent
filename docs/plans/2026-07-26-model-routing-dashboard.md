# Plan Eksekusi — Model Routing Dashboard Hermes

Tanggal: 2026-07-26
Repo target awal: `/home/ubuntu/.hermes/hermes-agent`

## Tujuan

Meningkatkan dashboard Hermes agar Kanjeng Raden Hijrah Assalam bisa mengatur model per role dengan mudah:

- Main Agent
- Delegation / Subagent
- Vision
- Compression
- Session Search / Summarization
- Auxiliary task lain yang sudah didukung Hermes

Prinsip utama: **extend fitur existing, bukan replace**. Fitur priority/fallback yang sudah ada wajib tetap hidup.

## Hasil audit awal

Read-only audit yang sudah dilakukan sebelum plan:

- Skill terkait sudah dimuat: `hermes-agent`, `plan`, `development-workflow`, `verify-before-speak`, `careful-execution`.
- Repo Hermes lokal ada di: `/home/ubuntu/.hermes/hermes-agent`.
- File frontend utama model dashboard ditemukan: `web/src/pages/ModelsPage.tsx`.
- File API helper frontend ditemukan: `web/src/lib/api.ts`.
- Backend dashboard utama ditemukan: `hermes_cli/web_server.py`.
- Endpoint auxiliary existing terdeteksi di backend: `GET /api/model/auxiliary`.
- Frontend sudah punya konsep assignment model via `UseAsMenu` dan auxiliary tasks di `ModelsPage.tsx`.
- Profile-scoped API frontend sudah mencakup:
  - `/api/model/info`
  - `/api/model/set`
  - `/api/model/auxiliary`
  - `/api/model/options`

Catatan penting: karena sudah ada sistem model/auxiliary existing, implementasi harus **mengembangkan alur yang ada**, bukan membuat sistem paralel baru.

## Non-negotiable requirements

- [ ] Priority existing tidak hilang.
- [ ] Fallback existing tidak hilang.
- [ ] Urutan fallback tetap bisa diatur jika fitur existing memang menyediakan reorder.
- [ ] Provider/model existing tetap terbaca.
- [ ] Config format lama tetap kompatibel.
- [ ] Unknown YAML keys dipertahankan.
- [ ] Save config harus merge, bukan overwrite total sembarangan.
- [ ] Backup config dibuat sebelum write.
- [ ] Ada diff preview sebelum save/apply.
- [ ] Preset tidak overwrite fallback secara diam-diam.
- [ ] Perubahan diverifikasi via API, UI, dan config read-back.

## Konsep UX final

Halaman: **Model Routing**

Urutan section:

1. **Active Role Routes**
   - Ringkasan route aktif:
     - Main Agent
     - Delegation / Subagent
     - Vision
     - Compression
     - Session Search
   - Status chip: active, inherits main, missing provider, unavailable, expensive warning.
   - Tombol: `Change`, `Test`, `Reset to inherit`.

2. **Provider Priority & Fallback**
   - Section existing tetap tampil.
   - Menampilkan chain provider/model fallback global.
   - Jika existing UI punya reorder, tetap dipakai.
   - Jika existing API belum clean untuk reorder, jangan dipaksakan di phase awal; expose read-only dulu lalu tambah reorder setelah schema jelas.

3. **Presets**
   Preset hanya mengisi **role routes**, bukan mengganti fallback:
   - Premium
   - Balanced
   - Cheap Fast
   - Manual

4. **Advanced**
   - Raw config preview terbatas pada model-related keys.
   - Diff preview sebelum apply.
   - Tombol apply disabled jika hasil validasi gagal.

## Data model yang harus dijaga

### Existing / global

- Main model/provider dari config Hermes existing.
- Existing provider priority/fallback format — harus di-discover dulu dari kode dan config lokal.

### Role-based routing

Gunakan schema Hermes yang sudah ada bila tersedia:

```yaml
auxiliary:
  <task>:
    provider: <provider>
    model: <model>
```

Untuk delegation, cek dulu canonical config Hermes. Kandidat yang harus diverifikasi dari kode/docs:

```yaml
delegation:
  provider: <provider>
  model: <model>
```

atau jika Hermes memakai model override format lain, ikuti format existing, bukan membuat format baru.

## File yang kemungkinan disentuh

Frontend:

- `web/src/pages/ModelsPage.tsx`
  - Tambah layout Model Routing / Role Routes.
  - Pertahankan model cards dan `UseAsMenu` existing.
  - Tambah preset cards dan diff/preview UI.

- `web/src/lib/api.ts`
  - Tambah client wrapper bila endpoint baru diperlukan.
  - Pastikan endpoint model tetap profile-scoped.

- Kemungkinan komponen shared:
  - `web/src/components/*`
  - `web/src/components/ui/*`

Backend:

- `hermes_cli/web_server.py`
  - Tambah endpoint routing summary bila existing endpoint belum cukup.
  - Tambah endpoint preview/diff bila belum ada.
  - Tambah endpoint save/apply yang membuat backup dan merge YAML.

Kemungkinan logic helper baru:

- `hermes_cli/model_routing_config.py` atau module sejenis, bila logic terlalu besar untuk `web_server.py`.

Docs/test:

- Tambah/update test sesuai struktur repo existing setelah discovery.

## Endpoint plan

Prioritas: pakai endpoint existing sebanyak mungkin.

Jika existing endpoint belum cukup, tambah minimal:

```http
GET  /api/model/routing
POST /api/model/routing/preview
PUT  /api/model/routing
POST /api/model/test
```

Respons `GET /api/model/routing` ideal:

```json
{
  "main": { "provider": "openai-codex", "model": "gpt-5.5" },
  "roles": [
    { "key": "delegation", "provider": "openrouter", "model": "deepseek-v4-flash", "source": "config" },
    { "key": "vision", "provider": "google", "model": "gemini-flash-latest", "source": "config" }
  ],
  "fallback": {
    "items": [],
    "source": "existing_config"
  },
  "warnings": []
}
```

## Eksekusi detail

### Phase 0 — Safety + sync

1. Load `verify-before-speak` dan `careful-execution` sebelum edit.
2. `git -C /home/ubuntu/.hermes/hermes-agent status`.
3. `git -C /home/ubuntu/.hermes/hermes-agent fetch origin`.
4. Cek apakah local behind/ahead sebelum edit.
5. Jangan commit/push tanpa approval eksplisit.

### Phase 1 — Discovery mendalam

1. Baca `web/src/pages/ModelsPage.tsx` full.
2. Baca semua type/interface model API di `web/src/lib/api.ts`.
3. Baca route backend sekitar:
   - `/api/model/info`
   - `/api/model/set`
   - `/api/model/auxiliary`
   - `/api/model/options`
4. Cari implementation fallback/priority existing:
   - frontend component
   - backend API
   - config schema
5. Baca `~/.hermes/config.yaml` model-related sections dengan masking credential.
6. Cek docs lokal Hermes terkait model config dan dashboard.

Deliverable phase 1: daftar exact file/API yang existing, dan gap yang perlu ditambah.

### Phase 2 — Backend implementation

1. Buat helper untuk read config model-related keys.
2. Buat helper untuk merge YAML preserving unknown keys.
3. Buat backup sebelum write:
   - `~/.hermes/config.yaml.backup-YYYYMMDD-HHMMSS`
4. Tambah diff preview:
   - old selected routing config
   - new selected routing config
   - jangan tampilkan API keys.
5. Tambah validation:
   - provider non-empty
   - model non-empty jika route explicit
   - vision model harus vision-capable jika capability metadata tersedia
   - preset tidak mengubah fallback kecuali user memilih manual change explicit.
6. Tambah/extend API test model memakai mekanisme existing jika sudah ada.

### Phase 3 — Frontend implementation

1. Refactor `ModelsPage.tsx` secara minimal agar tidak merusak existing cards.
2. Tambah `RoleRoutesPanel`.
3. Tambah/pertahankan `ProviderPriorityFallbackPanel`.
4. Tambah `PresetPanel`.
5. Tambah `AdvancedDiffPanel`.
6. Pastikan UI compact, jelas, tidak terlalu teknis.
7. Warna:
   - active: sky/cyan
   - warning: amber
   - success: emerald
   - error: rose
   - base: dark slate developer dashboard.

### Phase 4 — Verification

Wajib verifikasi dari beberapa layer:

1. Static/type check frontend:
   - jalankan lint/typecheck/build sesuai package scripts existing.
2. Backend test:
   - import/module check.
   - API curl untuk endpoint baru/existing.
3. Config safety:
   - preview diff menghasilkan perubahan sesuai role saja.
   - apply membuat backup.
   - read-back config memastikan unknown keys masih ada.
4. Regression check:
   - `/api/model/auxiliary` existing tetap jalan.
   - `/api/model/set` main model existing tetap jalan.
   - priority/fallback section masih tampil.
5. Browser check:
   - buka dashboard lokal.
   - cek console error.
   - screenshot/DOM verify section tampil.
6. Jangan restart gateway Hermes kecuali benar-benar diperlukan.

## Test cases minimum

- [ ] Load page Model Routing tanpa error.
- [ ] Current main model terbaca.
- [ ] Current auxiliary assignment terbaca.
- [ ] Delegation route bisa dibaca/disimpan jika schema tersedia.
- [ ] Preset `Balanced` mengubah role routes saja.
- [ ] Fallback config tidak berubah setelah apply preset.
- [ ] Manual edit satu role menghasilkan diff yang benar.
- [ ] Cancel preview tidak menulis config.
- [ ] Apply membuat backup config.
- [ ] Config YAML tetap parseable setelah apply.
- [ ] Test model menampilkan status yang jujur: OK / unavailable / missing key / unknown.

## Risiko dan mitigasi

| Risiko | Mitigasi |
|---|---|
| Format fallback existing belum jelas | Discovery dulu, jangan asumsi schema |
| Save config merusak unknown keys | Pakai YAML round-trip/merge; test read-back |
| Preset overwrite setting user | Preset hanya role routes; diff preview sebelum apply |
| Endpoint baru bentrok dengan profile management | Pastikan masuk profile-scoped prefix di frontend bila perlu |
| Vision salah diarahkan ke model text-only | Capability check / warning |
| UI terlalu teknis | Default ke summary + preset; raw YAML di Advanced |

## Open questions sebelum implementasi penuh

1. Apakah Kanjeng Raden Hijrah Assalam ingin halaman ini tetap bernama `Models` atau diganti label sidebar menjadi `Model Routing`?
2. Untuk delegation, apakah Hermes current config memakai `delegation.provider/model` atau format lain? Ini akan dijawab lewat discovery kode/config.
3. Apakah fallback priority existing perlu editable di phase pertama, atau cukup dipertahankan sesuai behavior existing dan ditampilkan jelas?

## Approval gate

Setelah plan ini disetujui, eksekusi dilakukan bertahap:

1. Discovery detail + laporan gap.
2. Implement backend kecil dulu.
3. Implement frontend.
4. Verifikasi penuh.
5. Tampilkan diff dan hasil test.
6. Baru commit/push jika Kanjeng Raden Hijrah Assalam menyetujui.
