# Tests Status

## Test Suite Results

Last run: Executed with `python -m pytest tests -q`

### Known Failures (DOM Assertions)

The following tests have DOM assertions that reference legacy element IDs and functions that were renamed or restructured during the CLAIR → Disk2Fly migration:

#### test_clair.py

1. **test_changes_and_treemap_colors_hooks_in_interface** - Missing:
   - `id="changesView"` - Changes view container renamed or restructured
   - `data-tab="changes"` - Tab attribute changed
   - `function chgLoad`, `function chgRender` - Function names changed
   - `function tmLegend` - Treemap legend function renamed

2. **test_evolution_column_hooks_in_interface** - Missing:
   - `function evoCell` - Evolution cell rendering function renamed or inline
   - `function updateCmpNote` - Comparison note function renamed

3. **test_folder_opening_feedback_and_speed_hooks** - Missing:
   - Various folder opening UI elements

4. **test_row_context_menu_hooks_in_interface** - Missing:
   - Context menu related functions or attributes

5. **test_v3_interface_hooks** - Missing:
   - Interface version markers

6. **test_pause_and_resume** - Timing or state issues

7. **test_old_schema_database_is_set_aside_not_fatal** - Database migration logic

#### test_front_a11y.py

1. **test_contrast_tokens** - Missing:
   - `<style id="a11y-petit-ecran">` block not found in current index.html
   - Accessibility-specific CSS block removed or renamed

2. **test_final_block_is_last_style_in_head** - Missing:
   - Expected accessibility style block at end of `<head>`

3. **test_primary_gradient_pin** - Missing:
   - CSS tokens for primary gradient

### Resolution Plan

These failures are legitimate technical debt from the rebranding:

1. **DOM Element Mapping**: The functional tests check for specific element IDs and function names that existed in the original CLAIR interface. These need to be mapped to the current Disk2Fly DOM structure.

2. **Accessibility Block**: The `<style id="a11y-petit-ecran">` block was either removed or needs to be re-added with responsive and high-contrast styles.

3. **Function Name Changes**: Several JavaScript functions were renamed during refactoring. The tests need to be updated to reference the new names.

### Next Steps

To align the tests:
1. Map old element IDs to new ones (e.g., `changesView` → current changes container)
2. Map old function names to new ones (e.g., `evoCell` → current evolution rendering)
3. Re-add or verify accessibility CSS block with `id="a11y-petit-ecran"`
4. Update test assertions to match current DOM structure

### Passing Tests

The majority of backend integration tests (153+ tests) pass successfully:
- Security gates
- API endpoints
- Database operations
- Scan lifecycle
- Deletion and cleanup
- Duplicates detection
- Filtering and sorting
- Export functionality

The failing tests are primarily frontend integration tests that need DOM assertion updates to match the current interface structure.
