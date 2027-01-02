"""Exercise the actual allocator methods with a CPU-only stand-in for D3D12 buffers."""
from pathlib import Path
src=Path('darner/native/crates/darner-pc/src/render/files_card.rs').read_text(encoding='utf-8')
def block(start):
 i=src.index(start);j=src.index('{',i);n=1
 while n:
  j+=1
  if src[j]=='{':n+=1
  if src[j]=='}':n-=1
 return src[i:j+1]
s='''#![allow(dead_code)]
use std::{sync::{Mutex,MutexGuard,Arc,atomic::{AtomicU64,Ordering::Relaxed}},time::Instant,collections::{BTreeMap,BTreeSet}};
const PLACEMENT:u64=512;
struct Chunk { bytes:u64 }
#[derive(Default)]
struct Card { snapshots: Arc<SnapshotPool> }
'''
s+=src[src.index('const SNAPSHOT_CHUNK'):src.index('/// Bytes of rows the card gets')]
s+=src[src.index('fn lock<T>'):src.index('impl Stretches')]+block('impl Stretches')
s+=src[src.index('struct PoolChunk'):src.index('/// Detiled rows of one level')]
s+='''impl Card {
 fn chunk(&self,bytes:u64)->Result<Arc<Chunk>,String>{Ok(Arc::new(Chunk{bytes}))}
'''
s+=src[src.index('    pub(super) fn snapshot_set_limit'):src.index('    /// Lays pieces (level, slice)')]+'}\n'
s+='#[test]\n'+block('fn idle_trim_obeys_the_batch_and_a_lowered_limit').replace('let Some(gpu) = Gpu::get() else { return };','').replace('Card::new(&gpu.device).expect("a card")','Card::default()')
s+='''
#[test]
fn external_reader_holds_a_chunk_until_released() {
 let card=Card::default();
 card.snapshot_set_limit(SNAPSHOT_CHUNK);
 let a=card.snapshot_alloc(4096).unwrap();
 let b=card.snapshot_alloc(8192).unwrap();
 let reader=a.chunk().clone();
 drop(a);
 card.snapshot_trim_batch(4);
 assert_eq!(card.snapshot_stats(),(SNAPSHOT_CHUNK,8192));
 drop(b);
 card.snapshot_set_limit(0);
 card.snapshot_trim_batch(4);
 assert_eq!(card.snapshot_stats(),(SNAPSHOT_CHUNK,0));
 drop(reader);
 card.snapshot_trim_batch(4);
 assert_eq!(card.snapshot_stats(),(0,0));
}
#[test]
fn repeated_batches_reclaim_only_empty_chunks() {
 for n in 1..=128u64 {
  let card=Card::default(); let size=SNAPSHOT_CHUNK;
  card.snapshot_set_limit(n*size);
  let mut blocks:Vec<_>=(0..n).map(|_|card.snapshot_alloc(size).unwrap()).collect();
  blocks.truncate((n/3) as usize);
  for round in 1..=32 {
   card.snapshot_trim_batch(4);
   assert_eq!(card.snapshot_stats(),(n.saturating_sub(4*round).max(n/3)*size,(n/3)*size));
  }
  drop(blocks);
  card.snapshot_trim();
  assert_eq!(card.snapshot_stats(),(0,0));
 }
}
'''
policy = Path('darner/native/crates/darner-pc/src/render/e3_pool.rs').read_text(encoding="utf-8")
s += """
mod e3_pool {
    use std::sync::atomic::AtomicU64;
    pub static CREATED: AtomicU64 = AtomicU64::new(0);
    pub static RELEASED: AtomicU64 = AtomicU64::new(0);
    pub static REUSED: AtomicU64 = AtomicU64::new(0);
    pub fn released(_:usize,_:u64,_:std::time::Duration,_:&str){}
""" + policy[policy.index('pub(super) fn spare'):policy.index('pub(super) static REUSED')] + """
}
#[test]
fn idle_reuse_allows_second_capture_then_returns_memory() {
 let card=Card::default();
 let size=SNAPSHOT_CHUNK;
 card.snapshot_set_limit(2*size);
 let a=card.snapshot_alloc(512).unwrap();
 let id=a.chunk_id;
 drop(a);
 card.snapshot_retire(4,true);
 assert_eq!(card.snapshot_stats(),(size,0));
 let b=card.snapshot_alloc(512).unwrap();
 assert_eq!(b.chunk_id,id);
 let reader=b.chunk().clone();
 drop(b);
 card.snapshot_set_limit(0);
 card.snapshot_retire(4,true);
 assert_eq!(card.snapshot_stats(),(size,0));
 drop(reader);
 card.snapshot_retire(4,true);
 assert_eq!(card.snapshot_stats(),(0,0));
}
#[test]
fn dedicated_blocks_and_forced_reclamation() {
 let card=Card::default();
 let size=SNAPSHOT_CHUNK;
 card.snapshot_set_limit(4*size);
 let a=card.snapshot_alloc(512).unwrap();
 let b=card.snapshot_alloc(size+512).unwrap();
 drop((a,b));
 card.snapshot_retire(4,true);
 assert_eq!(card.snapshot_stats(),(size,0));
 card.snapshot_trim();
 assert_eq!(card.snapshot_stats(),(0,0));
}
#[test]
fn idle_guard_respects_both_headrooms_and_fails_closed() {
 let g=1u64<<30;
 assert!(e3_pool::spare(true,Some((4*g,4*g,32*g))));
 assert!(!e3_pool::spare(false,Some((8*g,8*g,32*g))));
 assert!(!e3_pool::spare(true,Some((4*g-1,8*g,32*g))));
 assert!(!e3_pool::spare(true,Some((8*g,4*g-1,32*g))));
 assert!(!e3_pool::spare(true,None));
}
#[test]
fn repeated_fill_expire_does_not_grow_or_exceed_the_cap() {
 let card=Card::default();
 let size=SNAPSHOT_CHUNK;
 card.snapshot_set_limit(8*size);
 for _ in 0..100 {
   let v:Vec<_>=(0..16).map(|_|card.snapshot_alloc(size/2).unwrap()).collect();
   assert!(card.snapshot_alloc(512).is_err());
   drop(v);
   card.snapshot_retire(4,true);
   assert_eq!(card.snapshot_stats(),(8*size,0));
 }
 assert_eq!(card.snapshots.next.load(Relaxed),8);
 card.snapshot_retire(4,false);
 assert_eq!(card.snapshot_stats(),(4*size,0));
 card.snapshot_set_limit(size);
 card.snapshot_retire(4,true);
 assert_eq!(card.snapshot_stats(),(0,0));
}
"""
s=s.replace('super::e3_pool::','e3_pool::')
Path('logic.rs').write_text(s.replace('pub(super)','pub(crate)'),encoding='utf-8')
