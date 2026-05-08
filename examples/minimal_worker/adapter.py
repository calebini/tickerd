from __future__ import annotations

from dataclasses import dataclass, field

from tickerd.types import CycleEnvelope, ProcessResult, ReconcileResult, RuntimeMode, WorkItem


@dataclass
class MinimalWorkerAdapter:
    items: list[WorkItem] = field(default_factory=list)
    mode: RuntimeMode = RuntimeMode.ACTIVE
    processed_item_ids: list[str] = field(default_factory=list)
    observed_item_ids: list[str] = field(default_factory=list)
    reconcile_count: int = 0

    def read_mode(self) -> RuntimeMode:
        return self.mode

    def list_work_items(self, envelope: CycleEnvelope, limit: int) -> list[WorkItem]:
        return self.items[:limit]

    def process_work_item(
        self,
        item: WorkItem,
        envelope: CycleEnvelope,
        *,
        side_effects_allowed: bool,
    ) -> ProcessResult:
        if not side_effects_allowed:
            self.observed_item_ids.append(item.item_id)
            return ProcessResult.blocked("SIDE_EFFECTS_BLOCKED")
        self.processed_item_ids.append(item.item_id)
        self.items = [candidate for candidate in self.items if candidate.item_id != item.item_id]
        return ProcessResult.processed()

    def reconcile(self, envelope: CycleEnvelope, *, max_batches: int) -> ReconcileResult:
        self.reconcile_count += 1
        return ReconcileResult(ok=True)
