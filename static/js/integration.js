'use strict';
const protectedPages = new Set(['sell_product', 'edit_product', 'dashboard', 'my_products', 'requests', 'messages', 'profile', 'wishlist', 'reviews', 'report']);
categories.splice(categories.indexOf('Others'), 1);
async function api(path, method = 'GET', data) {
  const token = document.cookie.split('; ').find(v => v.startsWith('csrftoken='))?.split('=')[1] || '';
  const response = await fetch('/api/' + path, { method, credentials: 'same-origin', headers: { 'Content-Type': 'application/json', 'X-CSRFToken': decodeURIComponent(token) }, ...(data === undefined ? {} : { body: JSON.stringify(data) }) });
  const body = await response.json().catch(() => ({ error: 'Unexpected server response' }));
  if (!response.ok) throw Error(Array.isArray(body.error) ? body.error.join('; ') : body.error || 'Request failed');
  return body;
}
async function allProducts(query = '') {
  const result = [];
  for (let n = 1; ; n++) {
    const v = await api('products/?' + query + '&page=' + n);
    result.push(...v.results);
    if (result.length >= v.count || !v.results.length) break;
  }
  return result.map(p => ({ ...p, created: Date.parse(p.created) }));
}
async function load() {
  const session = await api('session/'); state.user = session.user;
  if (!state.user && protectedPages.has(page)) { location.href = 'login.html'; return; }
  state.products = await allProducts();
  if (state.user) {
    const [mine, w, r, p] = await Promise.all([allProducts('mine=1'), api('wishlist/'), api('requests/'), api('profile/')]);
    state.user = p; state.products = [...new Map([...state.products, ...(['my_products', 'dashboard', 'edit_product', 'requests'].includes(page) ? mine : [])].map(x => [x.id, x])).values()]; state.wishlist = w.results.map(x => x.id); state.requests = r.results;
    if (page === 'messages' && params.get('id')) {
      const id = params.get('id'); const m = await api('demo-messages/' + id + '/'); state.messages = { [id]: m.results.map(x => x.text) };
    }
  }
  render();
  if (document.body.dataset.publicRegistration === 'no') {
    document.querySelectorAll('a[href="register.html"]').forEach(a => a.remove());
    if (page === 'register') $('#app').innerHTML = '<div class="wrap">' + title('Controlled academic demo') + '<p>Public registration is disabled. Use a fictional demonstration account supplied by the administrator.</p><a class="btn" href="login.html">Login</a></div>';
  }
  document.querySelectorAll('.footer small').forEach(x => x.textContent = '© 2026 Campus Marketplace · Local academic demo; data stored in SQLite.');
}
routes.requests = () => side('<div class="panel"><h2>Purchase requests</h2>' + (state.requests.length ? state.requests.map(r => { const p = item(r.product_id); return '<div class="list-item"><div><b>' + esc(p?.title || 'Listing unavailable') + '</b><br>' + esc(r.status) + '</div>' + (r.status === 'Pending' ? (p?.owner ? '<button class="btn" data-transition="Accepted" data-id="' + r.id + '">Accept</button><button class="btn secondary" data-transition="Declined" data-id="' + r.id + '">Decline</button>' : '<button class="btn secondary" data-transition="Cancelled" data-id="' + r.id + '">Cancel</button>') : '') + '</div>' }).join('') : empty('No requests yet')) + '</div>', 'Purchase requests');
bindForms = function () {
  if (page === 'login') {
    $('#authForm')?.insertAdjacentHTML(
      'afterend',
      '<a href="/admin/" class="btn secondary full spacer">Admin Login</a>'
    );
  }
  const bind = (selector, action) => { const form = $(selector); if (!form) return; form.onsubmit = async e => { e.preventDefault(); if (form.dataset.busy) return; form.dataset.busy = '1'; try { await action(Object.fromEntries(new FormData(form))); } catch (err) { toast(err.message); } finally { delete form.dataset.busy; } } };
  const authForm = $('#authForm'); if (authForm) { authForm.querySelector('button').insertAdjacentHTML('beforebegin', field('Demo password', '<input type="password" name="password" required autocomplete="' + (page === 'register' ? 'new-password' : 'current-password') + '">')); $('.notice').textContent = 'Local academic demo. Use fictional details only.'; }
  bind('#authForm', async f => { await api(page === 'register' ? 'register/' : 'login/', 'POST', f); location.href = 'dashboard.html' });
  const listingForm = $('#listingForm'); let selectedImage, reading = false;
  if (listingForm) {
    const input = listingForm.elements.image, preview = $('#preview');
    input.closest('label').insertAdjacentHTML('afterend', '<button class="btn secondary" type="button" id="removeImage">Remove image</button><p class="fine">Use a product-only photo without faces or personal details.</p>');
    let selectionVersion = 0;
    input.onchange = () => { const version = ++selectionVersion; reading = false; const file = input.files[0]; if (!file) return; if (!isValidImage(file)) { input.value = ''; toast('Choose a PNG, JPEG or WebP under 1 MB.'); return; } reading = true; const reader = new FileReader(); reader.onload = () => { if (version !== selectionVersion) return; selectedImage = reader.result; preview.src = selectedImage; preview.hidden = false; reading = false; }; reader.onerror = () => { if (version !== selectionVersion) return; reading = false; toast('Unable to read image.'); }; reader.readAsDataURL(file); };
    $('#removeImage').onclick = () => { selectionVersion++; reading = false; selectedImage = null; input.value = ''; preview.hidden = true; preview.removeAttribute('src'); };
  }
  bind('#listingForm', async f => { if (reading) throw Error('Wait for image preview'); delete f.image; if (selectedImage !== undefined) f.image = selectedImage; f.price = Number(f.price); await api(page === 'edit_product' ? 'products/' + params.get('id') + '/' : 'products/', page === 'edit_product' ? 'PATCH' : 'POST', f); location.href = 'my_products.html' });
  bind('#profileForm', async f => { await api('profile/', 'PATCH', f); await load(); toast('Profile saved') });
  bind('#reportForm', async f => { if (!params.get('id')) throw Error('Open a product to report it'); await api('reports/', 'POST', { ...f, product: Number(params.get('id')) }); $('#reportForm').reset(); toast('Report saved') });
  const messageForm = $('#messageForm'); if (messageForm) { messageForm.elements.text.outerHTML = '<select name="text" class="control">' + options(['Is this item available?', 'What is the condition?', 'Thank you!']) + '</select>'; $('.sidebar-layout section .muted').textContent = 'Private demo drafts; not sent to any other user.'; }
  bind('#messageForm', async f => { await api('demo-messages/' + params.get('id') + '/', 'POST', f); await load(); toast('Draft saved') });
};
document.addEventListener('click', async e => {
  const b = e.target.closest('button'); if (!b) return; const d = b.dataset;
  if (!(b.id === 'logout' || d.save || d.request || d.status || d.delete || d.transition)) return;
  e.preventDefault(); e.stopImmediatePropagation(); if (!state.user) { location.href = 'login.html'; return; }
  if (b.disabled) return; b.disabled = true;
  try {
    if (b.id === 'logout') { await api('logout/', 'POST', {}); location.href = 'index.html'; return; }
    if (d.save) await api('wishlist/', 'POST', { product: Number(d.save) });
    if (d.request) await api('requests/', 'POST', { product: Number(d.request) });
    if (d.status) await api('products/' + d.status + '/', 'PATCH', { status: item(d.status).status === 'Sold' ? 'Available' : 'Sold' });
    if (d.delete) { if (!confirm('Delete this listing?')) return; await api('products/' + d.delete + '/', 'DELETE', {}); }
    if (d.transition) await api('requests/' + d.id + '/', 'PATCH', { status: d.transition });
    await load(); toast('Saved successfully');
  } catch (err) { toast(err.message); } finally { b.disabled = false; }
}, true);
load().catch(err => { $('#app').innerHTML = '<div class="wrap">' + title('Unable to load marketplace') + '<p>' + esc(err.message) + '</p><a href="index.html">Retry</a></div>' });
