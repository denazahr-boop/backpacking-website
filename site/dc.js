/*
 * Backpack.ing page runtime.
 * Renders a page template (with {{ value }}, <sc-for> and <sc-if>) from a
 * Component's renderVals(), and re-renders in place when setState() is called.
 * No dependencies, no network calls.
 */
(function () {
  'use strict';

  var LINKS = window.DC_LINKS || {};
  var ASSET = window.DC_ASSET || function (u) { return u; };

  function mapUrl(u) {
    if (typeof u !== 'string') return u;
    var m = u.match(/^([A-Za-z]+)\.dc\.html(#.*)?$/);
    if (m && LINKS[m[1]] !== undefined) return LINKS[m[1]] + (m[2] || '');
    return ASSET(u);
  }

  function lookup(scope, expr) {
    expr = expr.trim();
    if (expr === 'true') return true;
    if (expr === 'false') return false;
    var parts = expr.split('.');
    var v = scope;
    for (var i = 0; i < parts.length; i++) {
      if (v == null) return undefined;
      v = v[parts[i]];
    }
    return v;
  }

  var ONLY = /^\s*\{\{\s*([^}]+?)\s*\}\}\s*$/;
  var ANY = /\{\{\s*([^}]+?)\s*\}\}/g;

  function interp(str, scope) {
    return str.replace(ANY, function (_, e) {
      var v = lookup(scope, e);
      return v == null ? '' : String(v);
    });
  }

  // Build a fresh DOM subtree for `node` (template node) under `scope`.
  function build(node, scope, out) {
    if (node.nodeType === 3) {
      out.appendChild(document.createTextNode(interp(node.nodeValue, scope)));
      return;
    }
    if (node.nodeType !== 1) return;
    var tag = node.tagName.toLowerCase();
    var kids = node.content ? node.content.childNodes : node.childNodes;
    if (tag === 'sc-for') {
      var m = (node.getAttribute('list') || '').match(ONLY);
      var list = m ? lookup(scope, m[1]) : null;
      var as = node.getAttribute('as') || 'item';
      (list || []).forEach(function (item, i) {
        var s = Object.create(scope);
        s[as] = item;
        s.$index = i;
        for (var k = 0; k < kids.length; k++) build(kids[k], s, out);
      });
      return;
    }
    if (tag === 'sc-if') {
      var mv = (node.getAttribute('value') || '').match(ONLY);
      if (mv && lookup(scope, mv[1])) {
        for (var j = 0; j < kids.length; j++) build(kids[j], scope, out);
      }
      return;
    }
    var el = document.createElementNS(node.namespaceURI, node.localName);
    el.__h = {};
    for (var a = 0; a < node.attributes.length; a++) {
      var at = node.attributes[a];
      var name = at.name;
      if (name.indexOf('hint-placeholder') === 0) continue;
      var only = at.value.match(ONLY);
      if (/^on[A-Za-z]+$/.test(name) && only) {
        var fn = lookup(scope, only[1]);
        if (typeof fn === 'function') el.__h[name.slice(2).toLowerCase()] = fn;
        continue;
      }
      var val = at.value.indexOf('{{') >= 0 ? interp(at.value, scope) : at.value;
      if (name === 'href' || name === 'src' || name === 'poster') val = mapUrl(val);
      el.setAttribute(name, val);
    }
    for (var c = 0; c < kids.length; c++) build(kids[c], scope, el);
    out.appendChild(el);
  }

  var EVENTS = ['click', 'input', 'change', 'submit', 'keydown'];
  function listen(root) {
    EVENTS.forEach(function (type) {
      root.addEventListener(type, function (ev) {
        var n = ev.target;
        while (n && n !== root) {
          if (n.__h && n.__h[type]) { n.__h[type](ev); return; }
          n = n.parentNode;
        }
      });
    });
  }

  // Morph `cur` (live) to match `nxt` (fresh), keeping nodes such as the
  // playing video and the focused input.
  function sameKind(a, b) {
    return a.nodeType === b.nodeType && (a.nodeType !== 1 || a.tagName === b.tagName);
  }
  function morph(cur, nxt) {
    if (cur.nodeType === 3) {
      if (cur.nodeValue !== nxt.nodeValue) cur.nodeValue = nxt.nodeValue;
      return;
    }
    if (cur.nodeType !== 1) return;
    var i, at;
    for (i = cur.attributes.length - 1; i >= 0; i--) {
      at = cur.attributes[i].name;
      if (!nxt.hasAttribute(at)) cur.removeAttribute(at);
    }
    for (i = 0; i < nxt.attributes.length; i++) {
      at = nxt.attributes[i];
      if (cur.getAttribute(at.name) !== at.value) cur.setAttribute(at.name, at.value);
    }
    cur.__h = nxt.__h || {};
    var tag = cur.tagName;
    if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') {
      var v = nxt.getAttribute('value');
      if (v !== null && cur !== document.activeElement && cur.value !== v) cur.value = v;
    }
    morphChildren(cur, nxt);
    if (tag === 'SELECT') {
      var sv = nxt.getAttribute('value');
      if (sv !== null && cur.value !== sv) cur.value = sv;
    }
  }
  function morphChildren(cur, nxt) {
    var a = Array.prototype.slice.call(cur.childNodes);
    var b = Array.prototype.slice.call(nxt.childNodes);
    var n = Math.max(a.length, b.length);
    for (var i = 0; i < n; i++) {
      var x = a[i], y = b[i];
      if (!y) { cur.removeChild(x); continue; }
      if (!x) { cur.appendChild(y); continue; }
      if (sameKind(x, y)) morph(x, y);
      else cur.replaceChild(y, x);
    }
  }

  window.DCLogic = function DCLogic(props) {
    this.props = props || {};
    this.state = {};
  };
  window.DCLogic.prototype.setState = function (o) {
    Object.assign(this.state, o || {});
    if (this.__render) this.__render();
  };

  window.DCMount = function (rootEl, tplEl, Component, props) {
    var comp = new Component(props || {});
    var tpl = tplEl.content;
    function render() {
      var vals = comp.renderVals ? comp.renderVals() : {};
      var frag = document.createDocumentFragment();
      for (var i = 0; i < tpl.childNodes.length; i++) build(tpl.childNodes[i], vals, frag);
      var wrap = document.createElement('div');
      wrap.appendChild(frag);
      morphChildren(rootEl, wrap);
      // videos created by script need muted set as a property before autoplay works
      Array.prototype.forEach.call(rootEl.querySelectorAll('video[autoplay]'), function (v) {
        if (!v.muted) { v.muted = true; }
        if (v.paused && !(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches)) {
          var p = v.play(); if (p && p.catch) p.catch(function () {});
        }
      });
      // sync select values after insertion
      Array.prototype.forEach.call(rootEl.querySelectorAll('select[value]'), function (s) {
        if (s.value !== s.getAttribute('value')) s.value = s.getAttribute('value');
      });
    }
    var queued = false;
    comp.__render = function () {
      if (queued) return;
      queued = true;
      Promise.resolve().then(function () { queued = false; render(); });
    };
    listen(rootEl);
    render();
    if (location.hash) {
      var go = function () { var t = document.getElementById(location.hash.slice(1)); if (t) t.scrollIntoView(); };
      go();
      // photos above may still be loading; land on the target again once the page has settled
      window.addEventListener('load', go, { once: true });
      setTimeout(go, 600);
    }
    return comp;
  };
})();
