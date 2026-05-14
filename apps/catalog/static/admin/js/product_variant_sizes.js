(function () {
  'use strict';

  var SHOE_SIZES    = window.SHOE_SIZES    || [];
  var CLOTHES_SIZES = window.CLOTHES_SIZES || [];
  var CAT_TYPES     = window.CATEGORY_TYPES || {};

  function buildOptions(sizes, current) {
    return sizes.map(function (s) {
      return '<option value="' + s + '"' + (s === current ? ' selected' : '') + '>' + s + '</option>';
    }).join('');
  }

  function getSizesFor(catId) {
    return CAT_TYPES[String(catId)] === 'shoes' ? SHOE_SIZES : CLOTHES_SIZES;
  }

  function updateAllSizeSelects(sizes) {
    document.querySelectorAll('.variant-size-select, [id$="-size"]').forEach(function (sel) {
      var cur = sel.value;
      sel.innerHTML = buildOptions(sizes, sizes.indexOf(cur) !== -1 ? cur : sizes[0] || '');
    });
  }

  function currentCatId() {
    var el = document.getElementById('id_category');
    return el ? el.value : '';
  }

  function refresh() {
    updateAllSizeSelects(getSizesFor(currentCatId()));
  }

  function init() {
    var catSelect = document.getElementById('id_category');
    if (!catSelect) return;

    catSelect.addEventListener('change', refresh);
    refresh();

    // Handle dynamically added inline rows (Django 5 fires this event)
    document.addEventListener('django:formset:added', function (e) {
      var row = (e.detail && (e.detail.row || e.detail.formset)) || null;
      var sizes = getSizesFor(currentCatId());
      var targets = row
        ? row.querySelectorAll('.variant-size-select, [id$="-size"]')
        : document.querySelectorAll('.variant-size-select, [id$="-size"]');
      targets.forEach(function (sel) {
        sel.innerHTML = buildOptions(sizes, sizes[0] || '');
      });
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();