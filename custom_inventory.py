import pygame
import sys

# ---------- Configuration ----------
GRID_COLS = 10
GRID_ROWS = 4
CELL_SIZE = 48

SCREEN_W = 700
SCREEN_H = 850

BG_COLOR = (18, 17, 20)
SLOT_BG = (34, 32, 38)
SLOT_BORDER = (95, 85, 70)
EQUIP_BG = (30, 28, 34)
EQUIP_BORDER = (110, 95, 75)
TEXT_COLOR = (230, 225, 210)
MUTED_TEXT = (140, 135, 125)
GOLD = (212, 175, 55)
HIGHLIGHT = (255, 240, 150)
GREEN = (100, 220, 100)
RED = (220, 90, 90)

EQUIP_AREA_HEIGHT = 625
BACKPACK_ORIGIN = (110, 650)


# ---------- Item definition ----------
class Item:
    def __init__(self, name, w, h, color, equip_slot=None,
                 stats=None, desc="", icon_type="generic"):
        self.name = name
        self.w = w
        self.h = h
        self.color = color
        self.equip_slot = equip_slot
        self.stats = stats or {}
        self.desc = desc
        self.icon_type = icon_type
        self.grid_pos = None
        self.equipped = None


# ---------- Equipment slot ----------
class EquipSlot:
    def __init__(self, name, rect, accepts, silhouette):
        self.name = name
        self.rect = pygame.Rect(rect)
        self.accepts = accepts
        self.silhouette = silhouette
        self.item = None


# ---------- Backpack grid ----------
class InventoryGrid:
    def __init__(self, cols, rows):
        self.cols = cols
        self.rows = rows
        self.cells = {}

    def can_place(self, item, col, row):
        if col < 0 or row < 0:
            return False
        if col + item.w > self.cols or row + item.h > self.rows:
            return False
        for c in range(col, col + item.w):
            for r in range(row, row + item.h):
                if self.cells.get((c, r)) is not None:
                    return False
        return True

    def place(self, item, col, row):
        if not self.can_place(item, col, row):
            return False
        for c in range(col, col + item.w):
            for r in range(row, row + item.h):
                self.cells[(c, r)] = item
        item.grid_pos = (col, row)
        return True

    def remove(self, item):
        if item.grid_pos is None:
            return
        col, row = item.grid_pos
        for c in range(col, col + item.w):
            for r in range(row, row + item.h):
                self.cells.pop((c, r), None)
        item.grid_pos = None


# ---------- Shape drawing helpers ----------
def draw_shape(surface, rect, kind, color=(45, 45, 55), thickness=2):
    """Draw a simple placeholder shape inside the given rect."""
    cx, cy = rect.center
    rw, rh = rect.w, rect.h

    if kind == "sword":
        # Vertical blade + crossguard + pommel
        top = rect.y + 6
        bottom = rect.y + rh - 14
        pygame.draw.line(surface, color, (cx, top), (cx, bottom - 6), thickness)
        # crossguard
        gy = bottom - 6
        pygame.draw.line(surface, color, (cx - 10, gy), (cx + 10, gy), thickness)
        # grip
        pygame.draw.line(surface, color, (cx, gy), (cx, bottom + 6), thickness)
        # pommel
        pygame.draw.circle(surface, color, (cx, bottom + 6), 3, 1)

    elif kind == "dagger":
        # Shorter sword
        top = rect.y + rh // 3
        bottom = rect.y + rh - 10
        pygame.draw.line(surface, color, (cx, top), (cx, bottom - 4), thickness)
        pygame.draw.line(surface, color, (cx - 7, bottom - 4),
                         (cx + 7, bottom - 4), thickness)
        pygame.draw.line(surface, color, (cx, bottom - 4),
                         (cx, bottom + 4), thickness)

    elif kind == "axe":
        # Handle + blade on top
        pygame.draw.line(surface, color,
                         (cx - 6, rect.y + rh - 8), (cx + 6, rect.y + 10), thickness)
        # axe head
        pts = [(cx + 4, rect.y + 10), (cx + 20, rect.y + 18),
               (cx + 6, rect.y + 34), (cx - 2, rect.y + 24)]
        pygame.draw.polygon(surface, color, pts, thickness)

    elif kind == "polearm":
        # Long diagonal shaft + spear tip
        p1 = (rect.x + 8, rect.y + rh - 8)
        p2 = (rect.x + rw - 10, rect.y + 10)
        pygame.draw.line(surface, color, p1, p2, thickness)
        # tip
        tip = (p2[0] + 6, p2[1] - 6)
        pygame.draw.line(surface, color, p2, tip, thickness)
        # small cross blade
        mx, my = (p1[0] + p2[0]) // 2, (p1[1] + p2[1]) // 2
        pygame.draw.line(surface, color, (mx - 8, my + 4),
                         (mx + 8, my - 4), thickness)

    elif kind == "shield":
        # Heater shield shape
        w = min(rw - 14, 44)
        h = min(rh - 14, 52)
        x = cx - w // 2
        y = cy - h // 2
        pts = [
            (x, y),
            (x + w, y),
            (x + w, y + h * 0.55),
            (x + w // 2, y + h),
            (x, y + h * 0.55),
        ]
        pygame.draw.polygon(surface, color, pts, thickness)

    elif kind == "bow":
        # Arc
        pygame.draw.arc(surface, color,
                        (cx - 18, rect.y + 10, 36, rh - 20),
                        -1.2, 1.2, thickness)
        # string
        pygame.draw.line(surface, color, (cx - 8, rect.y + 14),
                         (cx - 8, rect.y + rh - 14), 1)

    elif kind == "helm":
        # Dome + face opening
        w = min(rw - 16, 44)
        h = min(rh - 16, 44)
        rect_dome = pygame.Rect(cx - w // 2, cy - h // 2 + 4, w, h)
        pygame.draw.arc(surface, color, rect_dome, 0, 3.14, thickness)
        pygame.draw.line(surface, color, (cx - w // 2, cy + 2),
                         (cx - w // 2 + 8, cy + 2), thickness)
        pygame.draw.line(surface, color, (cx + w // 2, cy + 2),
                         (cx + w // 2 - 8, cy + 2), thickness)
        pygame.draw.line(surface, color, (cx - w // 2, cy + 2),
                         (cx + w // 2, cy + 2), 1)
        # nose guard
        pygame.draw.line(surface, color, (cx, cy + 2), (cx, cy + h // 2), thickness)

    elif kind == "body":
        # Chest armor outline
        w = min(rw - 16, 44)
        h = min(rh - 16, 52)
        x = cx - w // 2
        y = cy - h // 2
        pts = [
            (x + w * 0.2, y),
            (x + w * 0.8, y),
            (x + w, y + h * 0.25),
            (x + w * 0.85, y + h),
            (x + w * 0.15, y + h),
            (x, y + h * 0.25),
        ]
        pygame.draw.polygon(surface, color, pts, thickness)

    elif kind == "gloves":
        # Palm + four fingers
        for i in range(4):
            fx = cx - 12 + i * 7
            pygame.draw.line(surface, color, (fx, cy - 12), (fx, cy + 4), thickness)
        pygame.draw.line(surface, color, (cx - 14, cy + 4),
                         (cx + 14, cy + 4), thickness)
        pygame.draw.line(surface, color, (cx - 14, cy + 4),
                         (cx - 14, cy + 12), thickness)
        pygame.draw.line(surface, color, (cx + 14, cy + 4),
                         (cx + 14, cy + 12), thickness)
        pygame.draw.line(surface, color, (cx - 14, cy + 12),
                         (cx + 14, cy + 12), thickness)

    elif kind == "boots":
        # Boot shape (L)
        pygame.draw.rect(surface, color, (cx - 10, cy - 14, 16, 22), thickness)
        pygame.draw.rect(surface, color, (cx - 10, cy + 6, 28, 8), thickness)

    elif kind == "belt":
        # Horizontal strap + buckle
        pygame.draw.rect(surface, color, (cx - 18, cy - 5, 36, 10), thickness)
        pygame.draw.rect(surface, color, (cx - 5, cy - 8, 10, 16), thickness)

    elif kind == "ring":
        pygame.draw.circle(surface, color, (cx, cy + 2), 9, thickness)
        pygame.draw.circle(surface, color, (cx, cy - 10), 3, thickness)

    elif kind == "amulet":
        # Chain arc + pendant
        pygame.draw.arc(surface, color, (cx - 14, cy - 16, 28, 22),
                        0.2, 2.9, thickness)
        pygame.draw.circle(surface, color, (cx, cy + 6), 6, thickness)

    elif kind == "charm":
        # Small diamond
        pts = [(cx, cy - 10), (cx + 8, cy), (cx, cy + 10), (cx - 8, cy)]
        pygame.draw.polygon(surface, color, pts, thickness)

    else:
        pygame.draw.rect(surface, color, (cx - 10, cy - 10, 20, 20), thickness)


# ---------- Main Inventory System ----------
class DiabloInventory:
    def __init__(self, screen):
        self.screen = screen
        self.grid = InventoryGrid(GRID_COLS, GRID_ROWS)
        self.grid_origin = BACKPACK_ORIGIN

        self.items = []
        self.dragging = None
        self.drag_offset = (0, 0)
        self.drag_origin = None
        self.hovered = None

        # Paper-doll equipment layout matching the supplied sketch.
        # Arm slots accept weapons and shields. Hand slots are for gloves.
        arm_equipment = {"weapon", "shield", "bow", "spear"}
        self.equip_slots = [
            EquipSlot("Head", (300, 15, 100, 100), "head", "helm"),
            EquipSlot("Left Shoulder", (165, 75, 105, 105), "shoulder", "body"),
            EquipSlot("Right Shoulder", (430, 75, 105, 105), "shoulder", "body"),
            EquipSlot("Neck", (310, 120, 80, 45), "amulet", "amulet"),
            EquipSlot("Left Arm", (165, 185, 110, 145), arm_equipment, "sword"),
            EquipSlot("Torso", (290, 185, 120, 145), "body", "body"),
            EquipSlot("Right Arm", (425, 185, 110, 145), arm_equipment, "shield"),
            EquipSlot("Left Ring 1", (70, 190, 65, 65), "ring", "ring"),
            EquipSlot("Left Ring 2", (70, 275, 65, 65), "ring", "ring"),
            EquipSlot("Right Ring 1", (565, 190, 65, 65), "ring", "ring"),
            EquipSlot("Right Ring 2", (565, 275, 65, 65), "ring", "ring"),
            EquipSlot("Left Hand", (165, 365, 105, 105), "gloves", "gloves"),
            EquipSlot("Right Hand", (430, 365, 105, 105), "gloves", "gloves"),
            EquipSlot("Belt", (300, 335, 100, 45), "belt", "belt"),
            EquipSlot("Legs", (290, 385, 120, 120), "legs", "body"),
            EquipSlot("Feet", (290, 515, 120, 80), "boots", "boots"),
        ]

        self._seed_items()

    def _seed_items(self):
        items = [
            Item("Small Charm", 1, 1, (180, 180, 100),
                 stats={"LCK": 2}, desc="A tiny charm.", icon_type="charm"),
            Item("Iron Dagger", 1, 2, (165, 165, 180), "weapon",
                 stats={"DMG": 8, "SPD": 3}, desc="Quick blade.", icon_type="dagger"),
            Item("Broad Axe", 2, 3, (190, 120, 80), "weapon",
                 stats={"DMG": 22, "STR": 4}, desc="Heavy axe.", icon_type="axe"),
            Item("Polearm", 2, 4, (180, 130, 95), "weapon",
                 stats={"DMG": 28, "STR": 6, "SPD": -2},
                 desc="Long reach weapon.", icon_type="polearm"),
            Item("Plate Mail", 2, 3, (100, 140, 200), "body",
                 stats={"DEF": 35, "STR": 2}, desc="Heavy armor.", icon_type="body"),
            Item("Leather Armor", 2, 2, (140, 100, 70), "body",
                 stats={"DEF": 14, "DEX": 1}, desc="Light armor.", icon_type="body"),
            Item("Iron Helm", 2, 2, (150, 150, 160), "head",
                 stats={"DEF": 16}, desc="Sturdy helm.", icon_type="helm"),
            Item("Leather Gloves", 2, 1, (120, 170, 120), "gloves",
                 stats={"DEF": 5, "DEX": 1}, desc="Simple gloves.", icon_type="gloves"),
            Item("Traveler Boots", 2, 1, (140, 120, 90), "boots",
                 stats={"DEF": 6, "SPD": 5}, desc="Fast boots.", icon_type="boots"),
            Item("Gold Ring", 1, 1, (220, 200, 80), "ring",
                 stats={"LCK": 5}, desc="A ring of fortune.", icon_type="ring"),
            Item("Buckler", 2, 2, (110, 140, 160), "shield",
                 stats={"DEF": 12}, desc="Small shield.", icon_type="shield"),
            Item("Short Sword", 1, 3, (170, 170, 190), "weapon",
                 stats={"DMG": 12, "SPD": 1}, desc="Reliable sword.", icon_type="sword"),
            Item("Leather Belt", 2, 1, (120, 95, 70), "belt",
                 stats={"DEF": 4}, desc="Holds potions.", icon_type="belt"),
        ]
        self.items.extend(items)

        # Initial backpack layout (10 cols x 4 rows)
        self.grid.place(self.items[0], 0, 0)  # charm 1x1
        self.grid.place(self.items[1], 1, 0)  # dagger 1x2
        self.grid.place(self.items[2], 2, 0)  # axe 2x3
        self.grid.place(self.items[4], 4, 0)  # plate 2x3
        self.grid.place(self.items[6], 6, 0)  # helm 2x2
        self.grid.place(self.items[8], 8, 0)  # boots 2x1
        self.grid.place(self.items[9], 8, 1)  # ring 1x1
        self.grid.place(self.items[10], 9, 1)  # buckler 2x2
        self.grid.place(self.items[12], 0, 2)  # belt 2x1
        self.grid.place(self.items[11], 0, 3)  # short sword 1x3
        self.grid.place(self.items[3], 6, 2)  # polearm 2x4
        self.grid.place(self.items[5], 8, 2)  # leather armor 2x2
        self.grid.place(self.items[7], 2, 3)  # gloves 2x1

    # ----- geometry -----
    def screen_to_grid(self, pos):
        mx, my = pos
        ox, oy = self.grid_origin
        return int((mx - ox) // CELL_SIZE), int((my - oy) // CELL_SIZE)

    def item_rect(self, item):
        if item.grid_pos is None:
            return None
        col, row = item.grid_pos
        ox, oy = self.grid_origin
        return pygame.Rect(ox + col * CELL_SIZE, oy + row * CELL_SIZE,
                           item.w * CELL_SIZE, item.h * CELL_SIZE)

    def item_at(self, pos):
        for item in reversed(self.items):
            if item.grid_pos is None:
                continue
            rect = self.item_rect(item)
            if rect and rect.collidepoint(pos):
                return item, "grid"
        for slot in self.equip_slots:
            if slot.item and slot.rect.collidepoint(pos):
                return slot.item, slot
        return None, None

    # ----- equipment compatibility -----
    @staticmethod
    def _slot_accepts_item(slot, item):
        if isinstance(slot.accepts, (set, tuple, list)):
            return item.equip_slot in slot.accepts
        return slot.accepts == item.equip_slot

    # ----- events -----
    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            item, source = self.item_at(event.pos)
            if item:
                self.dragging = item
                if source == "grid":
                    rect = self.item_rect(item)
                    self.drag_offset = (event.pos[0] - rect.x,
                                        event.pos[1] - rect.y)
                    self.drag_origin = ("grid", item.grid_pos)
                    self.grid.remove(item)
                else:
                    rect = source.rect
                    self.drag_offset = (event.pos[0] - rect.x,
                                        event.pos[1] - rect.y)
                    self.drag_origin = ("slot", source)
                    source.item = None
                    item.equipped = None

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.dragging:
                self._drop(self.dragging, event.pos)
                self.dragging = None
                self.drag_origin = None

        elif event.type == pygame.MOUSEMOTION:
            if self.dragging:
                self.hovered = None
            else:
                item, _ = self.item_at(event.pos)
                self.hovered = item

    def _restore_dragged_item(self, item):
        """Return an item to its original location after an invalid drop."""
        if not self.drag_origin:
            self._try_place_grid(item)
            return

        origin_type, origin_value = self.drag_origin
        if origin_type == "slot":
            origin_slot = origin_value
            if origin_slot.item is None:
                origin_slot.item = item
                item.equipped = origin_slot.name
                item.grid_pos = None
                return

        elif origin_type == "grid":
            col, row = origin_value
            if self.grid.place(item, col, row):
                item.equipped = None
                return

        # Last-resort recovery if the original position has become unavailable.
        if not self._try_place_grid(item):
            for slot in self.equip_slots:
                if self._slot_accepts_item(slot, item) and slot.item is None:
                    slot.item = item
                    item.equipped = slot.name
                    item.grid_pos = None
                    return

    def _drop(self, item, pos):
        # First, try the equipment slot directly under the cursor.
        for slot in self.equip_slots:
            if slot.rect.collidepoint(pos):
                if self._slot_accepts_item(slot, item):
                    old = slot.item
                    if old is not None and not self._try_place_grid(old):
                        self._restore_dragged_item(item)
                        return
                    slot.item = item
                    item.equipped = slot.name
                    item.grid_pos = None
                    if old is not None:
                        old.equipped = None
                    return
                break

        # Otherwise, try placing it in the backpack at the drop position.
        col, row = self.screen_to_grid(pos)
        dx = self.drag_offset[0] // CELL_SIZE
        dy = self.drag_offset[1] // CELL_SIZE
        if self.grid.place(item, col - dx, row - dy):
            item.equipped = None
            return

        # Preserve the original convenience: dropping outside the backpack can
        # equip an item into the first compatible empty slot.
        for slot in self.equip_slots:
            if self._slot_accepts_item(slot, item) and slot.item is None:
                slot.item = item
                item.equipped = slot.name
                item.grid_pos = None
                return

        self._restore_dragged_item(item)

    def _try_place_grid(self, item):
        for c in range(self.grid.cols):
            for r in range(self.grid.rows):
                if self.grid.place(item, c, r):
                    return True
        return False

    # ----- drawing -----
    def draw(self):
        self.screen.fill(BG_COLOR)
        self._draw_divider()
        self._draw_equipment()
        self._draw_backpack()
        self._draw_dragged()
        if self.hovered and not self.dragging:
            self._draw_tooltip(self.hovered)

    def _draw_divider(self):
        pygame.draw.line(self.screen, (70, 60, 50),
                         (0, EQUIP_AREA_HEIGHT), (SCREEN_W, EQUIP_AREA_HEIGHT), 2)
        title = pygame.font.SysFont("arial", 13, bold=True)
        self.screen.blit(title.render("EQUIPMENT", True, MUTED_TEXT), (16, 8))
        self.screen.blit(title.render("BACKPACK (10 x 4)", True, MUTED_TEXT),
                         (16, BACKPACK_ORIGIN[1] - 24))

    def _draw_equipment(self):
        # Subtle central body silhouette, kept behind the paper-doll slots.
        cx = SCREEN_W // 2
        col = (35, 33, 40)
        pygame.draw.circle(self.screen, col, (cx, 155), 28)
        pygame.draw.rect(self.screen, col, (cx - 38, 185, 76, 145))
        pygame.draw.rect(self.screen, col, (cx - 78, 190, 28, 135))
        pygame.draw.rect(self.screen, col, (cx + 50, 190, 28, 135))
        pygame.draw.rect(self.screen, col, (cx - 34, 335, 28, 175))
        pygame.draw.rect(self.screen, col, (cx + 6, 335, 28, 175))

        font = pygame.font.SysFont("arial", 11)
        for slot in self.equip_slots:
            pygame.draw.rect(self.screen, EQUIP_BG, slot.rect)
            pygame.draw.rect(self.screen, EQUIP_BORDER, slot.rect, 2)
            self.screen.blit(font.render(slot.name, True, MUTED_TEXT),
                             (slot.rect.x + 3, slot.rect.y + 2))
            if slot.item:
                inner = slot.rect.inflate(-6, -6)
                pygame.draw.rect(self.screen, slot.item.color, inner)
                pygame.draw.rect(self.screen, (220, 220, 220), inner, 2)
                # Dark shape on top of the item
                draw_shape(self.screen, inner, slot.item.icon_type,
                           (30, 30, 35), 2)
            else:
                draw_shape(self.screen, slot.rect, slot.silhouette)

    def _draw_backpack(self):
        ox, oy = self.grid_origin
        for c in range(GRID_COLS):
            for r in range(GRID_ROWS):
                rect = pygame.Rect(ox + c * CELL_SIZE, oy + r * CELL_SIZE,
                                   CELL_SIZE, CELL_SIZE)
                pygame.draw.rect(self.screen, SLOT_BG, rect)
                pygame.draw.rect(self.screen, SLOT_BORDER, rect, 1)
        outer = pygame.Rect(ox, oy, GRID_COLS * CELL_SIZE, GRID_ROWS * CELL_SIZE)
        pygame.draw.rect(self.screen, EQUIP_BORDER, outer, 2)

        font = pygame.font.SysFont("arial", 10)
        for item in self.items:
            if item is self.dragging or item.grid_pos is None:
                continue
            rect = self.item_rect(item)
            pygame.draw.rect(self.screen, item.color, rect)
            pygame.draw.rect(self.screen, (220, 220, 220), rect, 2)
            # Shape placeholder inside item
            draw_shape(self.screen, rect, item.icon_type, (30, 30, 35), 2)
            # Name in corner (tiny)
            self.screen.blit(font.render(item.name, True, (25, 25, 25)),
                             (rect.x + 3, rect.y + 2))

    def _draw_dragged(self):
        if not self.dragging:
            return
        mx, my = pygame.mouse.get_pos()
        w = self.dragging.w * CELL_SIZE
        h = self.dragging.h * CELL_SIZE
        rect = pygame.Rect(mx - self.drag_offset[0],
                           my - self.drag_offset[1], w, h)
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        surf.fill((*self.dragging.color, 190))
        self.screen.blit(surf, rect.topleft)
        draw_shape(self.screen, rect, self.dragging.icon_type, (30, 30, 35), 2)
        pygame.draw.rect(self.screen, HIGHLIGHT, rect, 2)

    def _draw_tooltip(self, item):
        equipped = None
        if item.equip_slot and item.equipped is None:
            for slot in self.equip_slots:
                if self._slot_accepts_item(slot, item) and slot.item is not None:
                    equipped = slot.item
                    break

        font_title = pygame.font.SysFont("arial", 13, bold=True)
        font_body = pygame.font.SysFont("arial", 11)

        lines = [(item.name, GOLD)]
        lines.append((f"Size: {item.w}x{item.h}", MUTED_TEXT))
        if item.desc:
            lines.append((item.desc, MUTED_TEXT))
        lines.append(("", TEXT_COLOR))

        for k, v in item.stats.items():
            if equipped and k in equipped.stats:
                diff = v - equipped.stats[k]
                if diff > 0:
                    lines.append((f"{k}: +{v}  (+{diff})", GREEN))
                elif diff < 0:
                    lines.append((f"{k}: +{v}  ({diff})", RED))
                else:
                    lines.append((f"{k}: +{v}  (=)", TEXT_COLOR))
            else:
                lines.append((f"{k}: +{v}", TEXT_COLOR))

        if equipped:
            lines.append(("", TEXT_COLOR))
            lines.append((f"Currently equipped: {equipped.name}", MUTED_TEXT))
            for k, v in equipped.stats.items():
                if k not in item.stats:
                    lines.append((f"  {k}: +{v} (would lose)", RED))

        padding = 8
        line_h = 16
        max_w = 0
        for i, (text, _) in enumerate(lines):
            if text:
                f = font_title if i == 0 else font_body
                max_w = max(max_w, f.size(text)[0])
        box_w = max_w + padding * 2
        box_h = len(lines) * line_h + padding * 2

        mx, my = pygame.mouse.get_pos()
        tx, ty = mx + 16, my + 16
        if tx + box_w > SCREEN_W:
            tx = mx - box_w - 16
        if ty + box_h > SCREEN_H:
            ty = my - box_h - 16
        tx, ty = max(4, tx), max(4, ty)

        box = pygame.Rect(tx, ty, box_w, box_h)
        s = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
        s.fill((12, 11, 14, 235))
        self.screen.blit(s, box.topleft)
        pygame.draw.rect(self.screen, (150, 130, 95), box, 1)

        y = ty + padding
        for i, (text, color) in enumerate(lines):
            if text:
                f = font_title if i == 0 else font_body
                self.screen.blit(f.render(text, True, color),
                                 (tx + padding, y))
            y += line_h


def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption("Diablo Style Paper-Doll Inventory")
    clock = pygame.time.Clock()
    inv = DiabloInventory(screen)

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            inv.handle_event(event)
        inv.draw()
        pygame.display.flip()
        clock.tick(60)


if __name__ == "__main__":
    main()
