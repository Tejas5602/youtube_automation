// Wrapper: renders this look only. Query ke baaki params (frame, v, cast) aage bhejta hai.
import build from './shot.js';
export default (stage, q) => {
  const Q = new URLSearchParams(q ? q.toString() : '');
  Q.set('look', 'jungle');
  return build(stage, Q);
};
