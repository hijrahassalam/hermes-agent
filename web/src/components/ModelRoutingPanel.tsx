import { useState, useEffect, useCallback } from "react";
import {
  api,
  type RoutingRole,
  type RoutingSummaryResponse,
  type RoutingPreset,
  type RoutingDiffChange,
} from "@/lib/api";
import { useToast } from "@nous-research/ui/hooks/use-toast";

// ── Status chip ──────────────────────────────────────────────────────────

const STATUS_STYLES: Record<string, { bg: string; text: string; dot: string; label: string }> = {
  active:         { bg: "bg-emerald-500/10 border-emerald-500/30", text: "text-emerald-400", dot: "bg-emerald-400", label: "Active" },
  inherits_main:  { bg: "bg-sky-500/10 border-sky-500/30",        text: "text-sky-400",      dot: "bg-sky-400",      label: "Inherits Main" },
  missing_provider: { bg: "bg-amber-500/10 border-amber-500/30",  text: "text-amber-400",    dot: "bg-amber-400",    label: "Missing" },
  unavailable:    { bg: "bg-rose-500/10 border-rose-500/30",      text: "text-rose-400",     dot: "bg-rose-400",     label: "Unavailable" },
};

function StatusChip({ status }: { status: string }) {
  const s = STATUS_STYLES[status] || STATUS_STYLES.missing_provider;
  return (
    <span className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-[11px] font-medium border ${s.bg} ${s.text}`}>
      <span className={`w-1.5 h-1.5 rounded-full ${s.dot}`} />
      {s.label}
    </span>
  );
}

// ── Role row ─────────────────────────────────────────────────────────────

function RoleRow({
  role,
  onEdit,
}: {
  role: RoutingRole;
  onEdit: (role: RoutingRole) => void;
}) {
  const displayProvider = role.provider || "(main)";
  const displayModel = role.model || "(auto)";

  return (
    <div className="flex items-center gap-3 px-4 py-3 rounded-lg bg-white/[0.02] border border-white/[0.06] hover:border-white/[0.1] transition-colors">
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <span className="text-sm font-medium text-zinc-100">{role.label}</span>
          <StatusChip status={role.status} />
        </div>
        <p className="text-[11px] text-zinc-500 mt-0.5">{role.description}</p>
      </div>
      <div className="text-right shrink-0">
        <div className="text-xs font-mono text-zinc-300">{displayProvider}</div>
        <div className="text-[11px] font-mono text-zinc-500">{displayModel}</div>
      </div>
      <button
        onClick={() => onEdit(role)}
        className="shrink-0 px-2.5 py-1.5 text-[11px] font-medium rounded-md bg-white/[0.05] hover:bg-white/[0.1] text-zinc-400 hover:text-zinc-200 border border-white/[0.08] transition-colors"
      >
        Change
      </button>
    </div>
  );
}

// ── Preset card ──────────────────────────────────────────────────────────

function PresetCard({
  preset,
  isActive,
  onApply,
}: {
  preset: RoutingPreset;
  isActive: boolean;
  onApply: () => void;
}) {
  const icon = preset.key === "premium" ? "💎" : preset.key === "balanced" ? "⚖️" : "⚡";
  return (
    <button
      onClick={onApply}
      className={`relative text-left p-4 rounded-xl border transition-all ${
        isActive
          ? "bg-sky-500/10 border-sky-500/40 ring-1 ring-sky-500/20"
          : "bg-white/[0.02] border-white/[0.06] hover:border-white/[0.12] hover:bg-white/[0.04]"
      }`}
    >
      <div className="flex items-center gap-2 mb-1">
        <span className="text-base">{icon}</span>
        <span className="text-sm font-semibold text-zinc-100">{preset.label}</span>
      </div>
      <p className="text-[11px] text-zinc-500 leading-relaxed">{preset.description}</p>
      {isActive && (
        <span className="absolute top-2 right-2 text-[10px] font-medium text-sky-400 bg-sky-500/20 px-1.5 py-0.5 rounded">
          Active
        </span>
      )}
    </button>
  );
}

// ── Diff preview modal ───────────────────────────────────────────────────

function DiffPreviewModal({
  changes,
  onConfirm,
  onCancel,
  loading,
}: {
  changes: RoutingDiffChange[];
  onConfirm: () => void;
  onCancel: () => void;
  loading: boolean;
}) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
      <div className="bg-zinc-900 border border-white/[0.1] rounded-2xl shadow-2xl w-full max-w-lg mx-4 overflow-hidden">
        <div className="px-6 py-4 border-b border-white/[0.06]">
          <h3 className="text-sm font-semibold text-zinc-100">Confirm Changes</h3>
          <p className="text-[11px] text-zinc-500 mt-0.5">
            {changes.length} role{changes.length !== 1 ? "s" : ""} will be updated. A config backup will be created.
          </p>
        </div>
        <div className="px-6 py-4 max-h-64 overflow-y-auto space-y-2">
          {changes.map((c) => (
            <div key={c.role} className="flex items-center gap-3 p-3 rounded-lg bg-white/[0.02] border border-white/[0.05]">
              <div className="flex-1 min-w-0">
                <div className="text-xs font-medium text-zinc-300">{c.label}</div>
                <div className="flex items-center gap-2 mt-1 text-[11px] font-mono">
                  <span className="text-zinc-500 line-through">{c.old.provider}/{c.old.model}</span>
                  <span className="text-zinc-600">→</span>
                  <span className="text-emerald-400">{c.new.provider}/{c.new.model}</span>
                </div>
              </div>
            </div>
          ))}
        </div>
        <div className="px-6 py-4 border-t border-white/[0.06] flex justify-end gap-2">
          <button
            onClick={onCancel}
            disabled={loading}
            className="px-4 py-2 text-xs font-medium rounded-lg bg-white/[0.05] hover:bg-white/[0.1] text-zinc-400 hover:text-zinc-200 border border-white/[0.08] transition-colors disabled:opacity-50"
          >
            Cancel
          </button>
          <button
            onClick={onConfirm}
            disabled={loading}
            className="px-4 py-2 text-xs font-semibold rounded-lg bg-sky-600 hover:bg-sky-500 text-white transition-colors disabled:opacity-50"
          >
            {loading ? "Applying…" : "Apply Changes"}
          </button>
        </div>
      </div>
    </div>
  );
}

// ── Main panel ───────────────────────────────────────────────────────────

export default function ModelRoutingPanel() {
  const [routing, setRouting] = useState<RoutingSummaryResponse | null>(null);
  const [presets, setPresets] = useState<RoutingPreset[]>([]);
  const [loading, setLoading] = useState(true);
  const [diffChanges, setDiffChanges] = useState<RoutingDiffChange[] | null>(null);
  const [applying, setApplying] = useState(false);
  const [activePreset, setActivePreset] = useState<string | null>(null);
  const { showToast } = useToast();

  const loadRouting = useCallback(async () => {
    try {
      const [routingRes, presetsRes] = await Promise.all([
        api.getModelRouting(),
        api.getRoutingPresets(),
      ]);
      setRouting(routingRes);
      setPresets(presetsRes.presets || []);
    } catch {
      showToast("Failed to load routing config", "error");
    } finally {
      setLoading(false);
    }
  }, [showToast]);

  useEffect(() => {
    loadRouting();
  }, [loadRouting]);

  const handlePresetApply = async (presetKey: string) => {
    setApplying(true);
    try {
      const result = await api.applyRoutingPreset(presetKey);
      if (result.noop) {
        showToast(`${presetKey} is already active`);
      } else {
        showToast(`Applied ${presetKey} — ${result.changes?.length || 0} roles updated`, "success");
        setActivePreset(presetKey);
      }
      loadRouting();
    } catch {
      showToast(`Failed to apply preset: ${presetKey}`, "error");
    } finally {
      setApplying(false);
    }
  };

  const handleEditRole = async (role: RoutingRole) => {
    // For now, show a simple prompt — TODO: integrate with ModelPickerDialog
    const newProvider = prompt(`Provider for ${role.label}:`, role.provider || "");
    if (newProvider === null) return;
    const newModel = prompt(`Model for ${role.label}:`, role.model || "");
    if (newModel === null) return;

    try {
      const routes: Record<string, { provider: string; model: string }> = {};
      routes[role.key] = { provider: newProvider, model: newModel };
      const diff = await api.previewRoutingChanges(routes);
      if (diff.is_noop) {
        showToast("No changes needed");
        return;
      }
      setDiffChanges(diff.changes);
    } catch {
      showToast("Failed to preview changes", "error");
    }
  };

  const handleConfirmApply = async () => {
    if (!diffChanges) return;
    setApplying(true);
    try {
      const routes: Record<string, { provider: string; model: string }> = {};
      for (const c of diffChanges) {
        routes[c.role] = { provider: c.new.provider, model: c.new.model };
      }
      await api.applyRoutingChanges(routes);
      showToast("Routing updated — backup created", "success");
      setDiffChanges(null);
      loadRouting();
    } catch {
      showToast("Failed to apply changes", "error");
    } finally {
      setApplying(false);
    }
  };

  if (loading) {
    return (
      <div className="animate-pulse space-y-4">
        <div className="h-8 bg-white/[0.03] rounded-lg w-48" />
        <div className="h-24 bg-white/[0.03] rounded-xl" />
        <div className="h-24 bg-white/[0.03] rounded-xl" />
      </div>
    );
  }

  if (!routing) return null;

  return (
    <div className="space-y-6">
      {/* ── Role Routes ─────────────────────────────────────────────── */}
      <section>
        <div className="flex items-center gap-2 mb-3">
          <span className="text-sm font-semibold text-zinc-100">🎯 Active Role Routes</span>
          <span className="text-[11px] text-zinc-500">{routing.roles.length + 1} roles</span>
        </div>

        {/* Main model row */}
        <div className="flex items-center gap-3 px-4 py-3 rounded-lg bg-sky-500/[0.05] border border-sky-500/20 mb-2">
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2">
              <span className="text-sm font-semibold text-sky-300">⭐ Main Agent</span>
              <StatusChip status="active" />
            </div>
            <p className="text-[11px] text-zinc-500 mt-0.5">Primary model for conversation and tool use</p>
          </div>
          <div className="text-right shrink-0">
            <div className="text-xs font-mono text-zinc-200">{routing.main.provider}</div>
            <div className="text-[11px] font-mono text-zinc-400">{routing.main.model}</div>
          </div>
        </div>

        {/* Other roles */}
        <div className="space-y-1.5">
          {routing.roles.map((role) => (
            <RoleRow key={role.key} role={role} onEdit={handleEditRole} />
          ))}
        </div>
      </section>

      {/* ── Fallback Chain ──────────────────────────────────────────── */}
      {routing.fallback.items.length > 0 && (
        <section>
          <div className="flex items-center gap-2 mb-3">
            <span className="text-sm font-semibold text-zinc-100">🔗 Fallback Chain</span>
            <span className="text-[11px] text-zinc-500">{routing.fallback.items.length} providers</span>
          </div>
          <div className="space-y-1">
            {routing.fallback.items.map((fb, i) => (
              <div key={i} className="flex items-center gap-3 px-4 py-2.5 rounded-lg bg-white/[0.02] border border-white/[0.05]">
                <span className="text-[11px] font-mono text-zinc-600 w-4">{i + 1}</span>
                <div className="flex-1 min-w-0">
                  <span className="text-xs font-mono text-zinc-300">{fb.provider}</span>
                  <span className="text-zinc-600 mx-1.5">/</span>
                  <span className="text-xs font-mono text-zinc-400">{fb.model}</span>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* ── Warnings ────────────────────────────────────────────────── */}
      {routing.warnings.length > 0 && (
        <div className="space-y-1.5">
          {routing.warnings.map((w, i) => (
            <div key={i} className="flex items-center gap-2 px-4 py-2.5 rounded-lg bg-amber-500/[0.05] border border-amber-500/20">
              <span className="text-amber-400 text-sm">⚠️</span>
              <span className="text-[11px] text-amber-300">{w.message}</span>
            </div>
          ))}
        </div>
      )}

      {/* ── Presets ─────────────────────────────────────────────────── */}
      <section>
        <div className="flex items-center gap-2 mb-3">
          <span className="text-sm font-semibold text-zinc-100">🎛 Presets</span>
          <span className="text-[11px] text-zinc-500">Quick role routing — doesn't touch fallback chain</span>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          {presets.map((p) => (
            <PresetCard
              key={p.key}
              preset={p}
              isActive={activePreset === p.key}
              onApply={() => handlePresetApply(p.key)}
            />
          ))}
        </div>
      </section>

      {/* ── Diff preview modal ──────────────────────────────────────── */}
      {diffChanges && (
        <DiffPreviewModal
          changes={diffChanges}
          onConfirm={handleConfirmApply}
          onCancel={() => setDiffChanges(null)}
          loading={applying}
        />
      )}
    </div>
  );
}
