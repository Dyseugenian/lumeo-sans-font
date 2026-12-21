// Injected only by tests/browser.py into the existing specimen.
(async () => {
  const check = (ok, message) => { if (!ok) throw Error(message) }
  const samples = [...document.querySelectorAll('.abc')]
  const weights = [...el('presets').children]
  await document.fonts.ready
  check([...document.fonts].filter(f => f.status === 'loaded').length === 20, 'Font loading')
  check(samples.length === 2 && weights.length === 9, 'Scripts or presets missing')
  el('italic').click()
  for (const [i, button] of weights.entries()) {
    button.click()
    const w = String((i + 1) * 100)
    check(button.getAttribute('aria-pressed') === 'true' && samples.every(s =>
      getComputedStyle(s).fontWeight === w && getComputedStyle(s).fontStyle === 'italic'), 'Weight ' + w)
  }
  el('weight').value = 437
  el('weight').dispatchEvent(new Event('input', {bubbles:true}))
  check(el('weightValue').value === '437' && !el('presets').querySelector('[aria-pressed=true]'), 'Slider')
  const articles = [...document.querySelectorAll('#reading article')]
  const bodyMatches = size => articles.every(a => getComputedStyle(a.querySelector('p')).fontSize === size)
  check(articles.length === 2 && bodyMatches('16px'), 'Reading default')
  for (const article of articles) {
    const style = getComputedStyle(article.querySelector('p'))
    check(style.fontWeight === '437' && style.fontStyle === 'italic', 'Reading style')
  }
  for (const width of [1200, 350]) {
    el('reading').style.width = width+'px'
    check(articles.every(a => a.scrollWidth <= a.clientWidth), 'Reading overflow')
    check((articles[0].offsetTop === articles[1].offsetTop) === (width > 720), 'Reading columns')
  }
  el('reading').style.removeProperty('width')
  el('bodySize').value = 'var(--size)'
  el('bodySize').dispatchEvent(new Event('change'))
  el('thin').click()
  check(samples.every(s => getComputedStyle(s).fontSize === '64px' &&
    getComputedStyle(s).fontWeight === '100'), 'Thin preset')
  el('swap').click()
  check(document.querySelector('.pair div').lang === 'ru', 'Swap scripts')
  check(bodyMatches('64px') && document.querySelector('#reading article').lang === 'ru', 'Reading controls')
  el('dark').click()
  check(root.classList.contains('dark'), 'Dark theme')
  el('jump').click()
  for (const italic of [false, true]) {
    if (italic) el('italic').click()
    check(el('map').open && el('all').childElementCount > 0 &&
      el('all').childElementCount === Number(el('count').textContent), 'Glyph map')
  }
  el('reset').click()
  check(el('weight').value === '400' && !el('dark').checked && !el('italic').checked, 'Reset')
  check(bodyMatches('16px'), 'Reading reset')
  return {checks: 1}
})().catch(e => ({error: String(e)})).then(result =>
  fetch(location.pathname, {method:'POST', body:JSON.stringify(result)}))
