"""Public contract of the inventory module.

Other modules import from here and nowhere else in `inventory`. Rules for this file:

- expose functions and types, never ORM models;
- functions exposed here never commit: the caller's use case owns the transaction;
- the inventory never imports another business module (tech-spec decision 5).

Used by the recipes module (Inventory 12 and 16), the production module (Inventory 14), the
sales module (Inventory 24) and the purchasing module (Inventory 54 and 55).
"""

from src.modules.inventory.database.model import MovementType, StockOrigin
from src.modules.inventory.normalization import clean_name, normalize_name
from src.modules.inventory.schemas.conservation_modes import (
    ShelfLifeOut,
    ShelfLifeUnit,
    check_shelf_life_hours,
    describe_shelf_life,
    shelf_life_out,
    to_hours,
)
from src.modules.inventory.schemas.items import BaseUnit, ItemKind, StockLevel, Unit
from src.modules.inventory.services.catalog import (
    ItemCatalogEntry,
    get_conservation_mode_catalog,
    get_item_catalog,
)
from src.modules.inventory.services.conservation_modes import (
    ConservationModeInfo,
    ConservationModeUsage,
    ShelfLife,
    get_conservation_modes,
    register_usage_check,
)
from src.modules.inventory.schemas.lots import LotModeOut, LotRefOut, LotStatus, PortioningKind, PortionStatus
from src.modules.inventory.services.lots import (
    CreatedLot,
    LotAllocationInfo,
    LotInfo,
    LotRef,
    LotRequest,
    ReferenceAllocation,
    get_lots,
    get_reference_allocations,
    list_lots_to_use,
)
from src.modules.inventory.services.resale import ResaleMark, mark_resale
# Reads for the stock count module (Inventory 27)
from src.modules.inventory.services.count_reads import (
    CycleLedgerTotal,
    DatedReversal,
    EntryWindow,
    ItemPackageInfo,
    LabelExit,
    LabelExitKind,
    LedgerLineInfo,
    LedgerTotal,
    StockMarker,
    get_cycle_ledger_totals,
    get_dated_reversals,
    get_item_ledger_totals,
    get_label_exits,
    get_item_packages,
    get_lines_since,
    get_stock_markers,
    get_unlotted_balances,
    list_active_item_ids,
    ItemGroupRef,
    get_group_refs,
    get_item_groups,
    has_cmv_group,
    list_cmv_countable_item_ids,
    list_countable_item_ids,
    list_countable_item_ids_of_groups,
    lock_stock_items,
)
from src.modules.inventory.services.count_ledger import (
    CountBalanceNegativeError,
    CountDiscard,
    CountItemReplacedError,
    CountLabelStateError,
    CountLine,
    CountLotLine,
    CountPosting,
    CountReversal,
    CountReversalBalanceError,
    CountReversalConflictError,
    CountReversalLabelError,
    CountSupersededError,
    CountSurplusWithoutCostError,
    PostedCountLine,
    ReversedCountLine,
    post_count_discards,
    post_stock_count,
    reverse_stock_count,
)
from src.modules.inventory.database.model import LossCause
from src.modules.inventory.schemas.declared_losses import DeclaredLossOut, DeclareLossRequest
from src.modules.inventory.services.declared_losses import (
    LossLine,
    OrderLoss,
    declare_losses,
    post_order_loss,
    register_declared_loss,
)
from src.modules.inventory.services.loss_reads import LossReason, LossTotal, get_loss_totals
from src.modules.inventory.services.production_output import (
    EstimatedLine,
    EstimateLine,
    ProductionOutput,
    post_production_output,
)
from src.modules.inventory.services.contract import StockReference, StockShortage

# Purchases, for the purchasing module (Inventory 54, purchasing decision 5): the Entrada of a received
# order item and its reversal. Nothing commits.
from src.modules.inventory.schemas.movements import PurchaseRequest
# Reads for the purchasing module (Inventory 55): suppliers of each item, the last purchase and the supplier summary
from src.modules.inventory.services.purchase_reads import (
    ItemSupplierLink,
    LastPurchase,
    PurchaseTotal,
    RecentPurchase,
    SupplierLastPurchase,
    SupplierSummary,
    get_item_supplier_links,
    get_last_purchases,
    get_purchase_totals,
    get_recent_purchases,
    get_supplier_last_purchases,
    get_supplier_summaries,
)
from src.modules.inventory.services.purchase_ledger import (
    PostedPurchase,
    ReversedPurchase,
    post_purchase_entry,
    reverse_purchase_entry,
)
from src.modules.inventory.services.semi_prepared import (
    InventoryContractError,
    SemiPreparedInUseError,
    SemiPreparedNameTakenError,
    SemiPreparedRequest,
    create_semi_prepared,
    delete_semi_prepared,
    rename_semi_prepared,
    set_semi_prepared_category,
    set_semi_prepared_status,
)
# The change of the unit of an item (Inventory 62): the lock every writer of a row pointing to an item takes
# first, the contract of the modules and the chains of replaced items
from src.modules.inventory.conversion import ItemLineage, UnitConversion
from src.modules.inventory.services.references import claim_item_references, hold_item_references
from src.modules.inventory.services.replacement import (
    NewItem,
    RecipeChange,
    ReplacedItem,
    ReplacementBlock,
    ReplacementChoices,
    ReplacementHandler,
    ReplacementPlan,
    get_item_lineage,
    register_replacement_handler,
)
from src.modules.inventory.services.stock_items import StockItemInfo, get_stock_items, search_item_ids
# Operational mode (Inventory 22): the reads the device makes, by TenantContext, and its writes,
# which take the device_id. Implementation in the services; this file only re-exports.
from src.modules.inventory.schemas.categories import CategoryOptionOut
from src.modules.inventory.schemas.items import ItemCookOut, ItemListOut, ListItemsQuery
from src.modules.inventory.schemas.labels import LabelPrintRequest, LotInputOut, LotLabelsOut, LotMovementOut
from src.modules.inventory.schemas.lots import (
    AnyLotListOut,
    AnyLotOut,
    DiscardRequest,
    ListLotsQuery,
    LotByCodeQuery,
    LotCookListOut,
    LotCookOut,
    LotListOut,
    LotLossRequest,
    LotOut,
    LotsSummaryOut,
)
from src.modules.inventory.services.categories import list_category_options
from src.modules.inventory.services.items import list_items
from src.modules.inventory.schemas.label_uses import (
    LabelInfoOut,
    LabelQuery,
    LabelUseOut,
    LabelUseRequest,
    LabelUseReversalRequest,
    PortionNumber,
)
from src.modules.inventory.schemas.lots import LotPortionOut
from src.modules.inventory.schemas.movements import MovementQuantity
from src.modules.inventory.services.label_uses import (
    CountLabel,
    get_count_labels,
    get_label,
    list_lot_uses,
    register_label_use,
    resolve_label,
    reverse_label_reading,
    reverse_label_use,
    use_label,
)
from src.modules.inventory.services.labels import (
    get_lot_labels,
    list_lot_inputs,
    list_lot_movements,
    register_label_prints,
)
from src.modules.inventory.services.lots import (
    discard_lot,
    get_lot_by_code_out,
    get_lot_out,
    list_lots,
    register_lot_loss,
)
from src.modules.inventory.services.lots import get_summary as get_lots_summary
from src.modules.inventory.units import (
    base_unit_of,
    factor_to_base,
    format_quantity,
    is_compatible,
    round_to_base,
    to_base,
    to_display,
)

__all__ = [
    # Units and names: a recipe line converts and normalizes as the inventory does (decisions 11 and 13)
    "BaseUnit",
    "ItemKind",
    "StockLevel",
    "Unit",
    "base_unit_of",
    "clean_name",
    "factor_to_base",
    "format_quantity",  # messages of other modules speak quantities as the inventory (Production 01)
    "is_compatible",
    "round_to_base",  # the sales round the expected consumption as the stock does (Sales 20)
    "normalize_name",
    "to_base",
    "to_display",
    # Reads
    "StockItemInfo",
    "get_stock_items",
    "search_item_ids",
    # The item of a sub-recipe
    "InventoryContractError",
    "SemiPreparedInUseError",  # Inventory 69
    "SemiPreparedNameTakenError",
    "SemiPreparedRequest",
    "create_semi_prepared",
    "delete_semi_prepared",  # Inventory 69
    "rename_semi_prepared",
    "set_semi_prepared_category",
    "set_semi_prepared_status",
    # References to another module's document and shortages of a posting
    "StockOrigin",
    "StockReference",
    "StockShortage",
    # Losses in the ledger (Inventory 29 and 39)
    "LossCause",
    "DeclaredLossOut",
    "DeclareLossRequest",
    "DiscardRequest",
    "LotLossRequest",
    "OrderLoss",
    "post_order_loss",
    "register_lot_loss",
    "LossLine",
    "declare_losses",
    "register_declared_loss",
    "EstimateLine",
    "EstimatedLine",
    "ProductionOutput",
    "post_production_output",
    # Ledger of validated counts (Inventory 28): the stock count module is the only writer
    "CountBalanceNegativeError",
    "CountDiscard",
    "CountItemReplacedError",
    "CountLabelStateError",
    "CountLine",
    "CountLotLine",
    "CountPosting",
    "CountReversal",
    "CountReversalBalanceError",
    "CountReversalConflictError",
    "CountReversalLabelError",
    "CountSupersededError",
    "CountSurplusWithoutCostError",
    "LedgerLineInfo",
    "MovementType",
    "PostedCountLine",
    "ReversedCountLine",
    "get_lines_since",
    # Totals of the ledger for the count report and the CMV (Stock-Count 18)
    "EntryWindow",
    "LedgerTotal",
    "get_item_ledger_totals",
    # By operational day, for the period CMV (Stock-Count 23)
    # By cycle, between closings (Inventory 37 §6.2 and §6.3): the CMV by closings and the reversals dated later
    "CycleLedgerTotal",
    "DatedReversal",
    "get_cycle_ledger_totals",
    "get_dated_reversals",
    "lock_stock_items",
    "post_count_discards",
    "post_stock_count",
    "reverse_stock_count",
    # Labels (Inventory 30): read on the device and by the counts. The functions the
    # device calls commit, as its other writes (Inventory 22); use_label never does
    "CountLabel",
    "LabelExit",
    "LabelExitKind",
    "LabelInfoOut",
    "LabelQuery",
    "LabelUseOut",
    "LabelUseRequest",
    "LabelUseReversalRequest",
    # The device batch of labels builds its operations with them (Operational 09)
    "LotPortionOut",
    "MovementQuantity",
    "PortionNumber",
    "PortionStatus",
    "get_count_labels",
    "get_label",
    "get_label_exits",
    "list_lots_to_use",
    "list_lot_uses",
    "register_label_use",
    "resolve_label",
    "reverse_label_reading",
    "reverse_label_use",
    "use_label",
    # Resale items (Inventory 24): the sales module marks one while pairing a product
    "ResaleMark",
    "mark_resale",
    # Conservation modes and shelf lives (Inventory 16): recipes and orders use the same periods
    "ConservationModeInfo",
    "ConservationModeUsage",
    "ShelfLife",
    "ShelfLifeOut",
    "ShelfLifeUnit",
    "check_shelf_life_hours",
    "describe_shelf_life",
    # Catalogs matched by name, for the import of recipes (Inventory 68)
    "ItemCatalogEntry",
    "get_conservation_mode_catalog",
    "get_item_catalog",
    "get_conservation_modes",
    "register_usage_check",
    "shelf_life_out",
    "to_hours",
    # Lots of semi-prepared items (Inventory 17): created by the completion of an order and read by it
    "CreatedLot",
    "LotAllocationInfo",
    "LotInfo",
    "LotModeOut",
    "LotRef",
    "LotRefOut",
    "LotRequest",
    "LotStatus",
    "PortioningKind",
    "ReferenceAllocation",
    "get_lots",
    "get_reference_allocations",
    # Operational mode (Inventory 22)
    "list_lots",
    "get_lots_summary",
    "get_lot_out",
    "get_lot_by_code_out",
    "get_lot_labels",
    "list_lot_movements",
    "list_lot_inputs",
    "list_items",
    "list_category_options",
    "register_label_prints",
    "discard_lot",
    "ListLotsQuery",
    "LotByCodeQuery",
    "LotListOut",
    "AnyLotListOut",
    "AnyLotOut",
    "LotCookListOut",
    "LotCookOut",
    "ItemCookOut",
    "LotOut",
    "LotsSummaryOut",
    "LabelPrintRequest",
    "LotInputOut",
    "LotLabelsOut",
    "LotMovementOut",
    "ListItemsQuery",
    "ItemListOut",
    "CategoryOptionOut",
    # Reads for the stock count module (Inventory 27)
    "StockMarker",
    "ItemPackageInfo",
    "get_stock_markers",
    "get_unlotted_balances",
    "get_item_packages",
    "list_active_item_ids",
    "list_countable_item_ids",
    "list_cmv_countable_item_ids",
    "has_cmv_group",
    "ItemGroupRef",
    "get_item_groups",
    "get_group_refs",
    "list_countable_item_ids_of_groups",
    # Purchases, for the purchasing module (Inventory 54)
    "PurchaseRequest",
    "PostedPurchase",
    "ReversedPurchase",
    "post_purchase_entry",
    "reverse_purchase_entry",
    # Reads for the purchasing module (Inventory 55)
    "ItemSupplierLink",
    "LastPurchase",
    "SupplierSummary",
    "get_item_supplier_links",
    "get_last_purchases",
    "get_supplier_summaries",
    # Purchases by item and supplier, for the dashboard (Inventory 67)
    "PurchaseTotal",
    "SupplierLastPurchase",
    "get_purchase_totals",
    "get_supplier_last_purchases",
    # The two latest purchases of each item, for the dashboard (Inventory 72)
    "RecentPurchase",
    "get_recent_purchases",
    # Losses by cause, for the dashboard (Inventory 71)
    "LossReason",
    "LossTotal",
    "get_loss_totals",
    # The change of the unit of an item (Inventory 62)
    "ItemLineage",
    "NewItem",
    "RecipeChange",
    "ReplacedItem",
    "ReplacementBlock",
    "ReplacementChoices",
    "ReplacementHandler",
    "ReplacementPlan",
    "UnitConversion",
    "get_item_lineage",
    "hold_item_references",
    "claim_item_references",  # Inventory 69: the deletion of a recipe
    "register_replacement_handler",
]
