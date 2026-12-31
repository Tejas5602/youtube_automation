// Wrapper: is look ko akela render karta hai. Query ke baaki params (cast, gkind,
// gmode, frame, v) aage bhejta hai — warna har video mein wahi log, wahi bhoot.
import build from './shot.js';
export default (stage, q) => {
  const Q = new URLSearchParams(q ? q.toString() : '');
  Q.set('look', 'kabristan');
  return build(stage, Q);
};
