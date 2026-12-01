const radioElement = elementFromPoint(0, 0);
const chain = [];
let el = radioElement;
while (el && el !== document.body) {
  const testid = el.getAttribute('data-testid') || el.getAttribute('aria-label') || '';
  const className = el.className ? Array.from(el.classList).slice(0, 5).join(' ') : '';
  chain.push({ tag: el.tagName, testid, className });
  el = el.parentElement;
}
return chain;

// Run in browser console after inspecting a suspected click thief:"""
// const midX = <center_x>, const midY = <center_y>;
// document.elementFromPoint(midX, midY).getAdjustedParentChain = getAdjustedParentChain;
// getAdjustedParentChain(midX, midY);
// TODO: spawn CLI script to call and return JSON for verification or Jenkins-style gating
