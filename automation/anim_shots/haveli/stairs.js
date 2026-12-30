// Wrapper: renders this look only (render.mjs takes one q per call).
import build from './shot.js';
const Q = new URLSearchParams('look=stairs');
export default (stage) => build(stage, Q);
