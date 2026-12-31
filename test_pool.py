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
Path('logic.rs').write_text(s.replace('pub(super)','pub(crate)'),encoding='utf-8')
