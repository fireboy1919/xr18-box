# Geometry Issues - Current Status

## Problems Found (April 7, 2026 - Evening)

When examining the generated STL files, multiple geometry bugs were discovered:

### 1. Floating Snap-Fit Parts
**Issue**: body_left.stl has 3 disconnected components (snap features not merged)
**Cause**: Snap-fits added AFTER splitting, positioned incorrectly, don't overlap with body
**Status**: ⚠️ STILL BROKEN in current version

### 2. Handle Cut in Half
**Issue**: lid_left/right each have 2 disconnected parts (handle separated from lid)
**Cause**: Handle added to full lid, then lid split at X=0 cuts through handle
**Status**: ⚠️ STILL BROKEN - handle should span both halves or be separate part

### 3. Size Too Close to Limit
**Issue**: 255.5mm is too close to 256mm, Orca Slicer rejects it
**Status**: ✓ FIXED - Reduced to 247.1mm (8.9mm safety margin)

### 4. Handle Recess Depth
**Issue**: Not verified but likely cutting through entire lid
**Status**: ⚠️ NEEDS VERIFICATION

---

## Root Cause Analysis

### Snap-Fit Geometry Problem

The current approach is flawed:
```python
# WRONG: Add snaps AFTER splitting
left_half = body.cut(cut_left)   # Split first
left_half = add_snap_male(left_half, ...)  # Then add snaps
```

This doesn't work because:
1. Snap features aren't positioned to overlap with body walls
2. CadQuery union() requires overlapping geometry to merge
3. Features added after splitting may be outside the split region

**Solution needed**: Rethink the entire snap-fit integration strategy.

### Handle Geometry Problem

Current approach:
```python
handle = make_handle()
lid = lid.union(handle)  # Add handle to full lid
lid_left = lid.cut(...)  # Split cuts through handle!
```

**Options to fix**:
1. Make handle a separate part (print separately, glue/snap on)
2. Add half-handles to each lid half individually
3. Use mounting brackets instead of integral handle

---

## Recommended Solution

### For Snap-Fits:
Either:
- **Option A**: Add snap features to FULL body before splitting, position them entirely on one side of X=0
- **Option B**: Make snap features part of the shell extrusion (not added after)
- **Option C**: Abandon snap-fits, use simple alignment pins + screws

### For Handle:
Either:
- **Option A**: Make handle a separate part (handle.stl printed once, glued/clipped to lid)
- **Option B**: Add mounting bosses to lid halves, handle clips between them
- **Option C**: Simpler fixed handles on each lid half

---

## Next Steps

1. **Decide on snap-fit approach** - Which option above?
2. **Decide on handle approach** - Which option above?
3. **Implement proper geometry**
4. **Validate with component counting** (should all be single solids)
5. **Test print small section** to verify fit

---

## User Decision Needed

@User: I need your input on how to proceed:

**For the body seam:**
- A) Keep trying to fix snap-fits (complex but no screws)
- B) Use simple alignment pins + M3 screws (reliable, requires hardware)
- C) Just friction fit with alignment pins (simplest)

**For the handle:**
- A) Print handle separately, clip/glue onto lid (clean split)
- B) Add mounting bosses, handle spans between halves (current attempt, not working)
- C) Two simple fixed handles, one per lid half (simplest)

Which combination do you prefer?
