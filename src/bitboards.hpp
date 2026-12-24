#pragma once
#include <array>
#include <cstdint>
#include <vector>
#include <algorithm>
#include <bit>
#include <cstdlib>

namespace PeriBitboards {
using U64 = uint64_t;
struct MagicEntry { U64 mask=0, magic=0; unsigned shift=0, offset=0, size=0; };
inline std::array<MagicEntry,64> rookEntry{}, bishopEntry{};
inline std::vector<U64> rookTable, bishopTable;
inline std::array<U64,64> knight{}, king{};
inline constexpr std::array<U64,64> rookMagic{0x80021620804001ULL,0x40001000200041ULL,0x200102200088040ULL,0x4080040800821000ULL,0x2200020004200810ULL,0x4b00020c000d0008ULL,0x1000c4183000600ULL,0x2080010000402c80ULL,0x8002800826864000ULL,0x410802000884000ULL,0xc01004010200100ULL,0x20300100100203cULL,0x450800801040080ULL,0x4010800200040080ULL,0x8804000208048110ULL,0xc40800080004100ULL,0xa2018880024004a0ULL,0x80848020004004ULL,0x1010410010200101ULL,0x2010008008008010ULL,0xa08010004110008ULL,0x802080104209040ULL,0x80040090010802ULL,0x280020000841069ULL,0x80c400080248000ULL,0x2048850100224008ULL,0x200800c0300040ULL,0x11400d0100201000ULL,0x41001100080204ULL,0x4802000200040810ULL,0x100080c00103601ULL,0x20084200043085ULL,0x100804000800022ULL,0x460401000402002ULL,0x8309002001001044ULL,0x800800801000ULL,0x800800800400ULL,0xb542040080800200ULL,0x1041000401000200ULL,0x318b04a000401ULL,0x280082000484000ULL,0x80400081010030ULL,0x10002000108080ULL,0x12010002101000aULL,0x801000408010012ULL,0x4008002008004ULL,0xad1005200110014ULL,0x4000004110820004ULL,0x9400400080003080ULL,0x802200490200ULL,0x1521100080200280ULL,0x9021000824100100ULL,0x81080080840280ULL,0x2000904100200ULL,0x130024801302400ULL,0x102008100442200ULL,0x80984063800101ULL,0x16810201412812ULL,0x40200101603008c1ULL,0x2851100004082101ULL,0x1049001002880005ULL,0x81000804000201ULL,0x100020901208410cULL,0x101064400813102ULL};
inline constexpr std::array<U64,64> bishopMagic{0x24e0440c00802202ULL,0x881808841a4500ULL,0x29c1021085004190ULL,0x18c4041080042020ULL,0x841104000008108ULL,0x890828080880c088ULL,0x6021024062018ULL,0x2000404044104040ULL,0x9000504104a0210ULL,0x88390204040820ULL,0x4001420082008402ULL,0x28108048b001142ULL,0x1c00140421001008ULL,0x8021212200400ULL,0x80000581a082004ULL,0x3000048208027204ULL,0x120004044148482ULL,0x4021000808108090ULL,0x84011808009452ULL,0x11c802242020e000ULL,0x124002210140002ULL,0x4009008200420200ULL,0x830202100202ULL,0x9002042500420200ULL,0xa60200004480210ULL,0x402481020480080ULL,0x8001100101004200ULL,0x6240104004004080ULL,0x1124848014002000ULL,0x180200204100a0ULL,0x8020890844880800ULL,0x802009040204ULL,0x410042041100280ULL,0x804022000020440ULL,0x2418280400480024ULL,0x801080800420a00ULL,0x4002248400020020ULL,0x3020004102038084ULL,0x84280110601c0200ULL,0x2004004208088080ULL,0x8022220041210ULL,0x820e0120000440ULL,0x2002201020822ULL,0x2019000804ULL,0x211204c10101100ULL,0x604808081001200ULL,0x1010029204030041ULL,0x1008090102110621ULL,0x2015002100c00ULL,0x6002c040404400aULL,0xc030002201100011ULL,0x4040008020884000ULL,0x248000903040100ULL,0xc010092008008040ULL,0x6008084108020494ULL,0x28102182008e0042ULL,0x10210820842002ULL,0x4080020111491002ULL,0x108100084008800ULL,0x22242100420221ULL,0x10a8008110020210ULL,0x400019122a900102ULL,0x800a1051080300ULL,0x420222088008080ULL};
inline constexpr int df[8]={1,-1,0,0,1,1,-1,-1};
inline constexpr int dr[8]={0,0,1,-1,1,-1,1,-1};
inline U64 rayAttacks(int sq,U64 occ,bool bishop){
 U64 a=0; int f=sq&7,r=sq>>3; int lo=bishop?4:0,hi=bishop?8:4;
 for(int d=lo;d<hi;++d){int x=f+df[d],y=r+dr[d];while(x>=0&&x<8&&y>=0&&y<8){U64 b=U64(1)<<(y*8+x);a|=b;if(occ&b)break;x+=df[d];y+=dr[d];}}
 return a;
}
inline U64 relevantMask(int sq,bool bishop){
 U64 m=0;int f=sq&7,r=sq>>3;int lo=bishop?4:0,hi=bishop?8:4;
 for(int d=lo;d<hi;++d){int x=f+df[d],y=r+dr[d];while(x>=0&&x<8&&y>=0&&y<8){int nx=x+df[d],ny=y+dr[d];if(nx<0||nx>=8||ny<0||ny>=8)break;m|=U64(1)<<(y*8+x);x=nx;y=ny;}}
 return m;
}
inline U64 subsetOccupancy(unsigned index,U64 mask){U64 o=0;unsigned bit=0;while(mask){unsigned sq=std::countr_zero(mask);mask&=mask-1;if(index&(1u<<bit))o|=U64(1)<<sq;++bit;}return o;}
inline void buildSlider(bool bishop){
 auto& entries=bishop?bishopEntry:rookEntry;auto& table=bishop?bishopTable:rookTable;const auto& magics=bishop?bishopMagic:rookMagic;
 size_t total=0;
 for(int sq=0;sq<64;++sq){U64 mask=relevantMask(sq,bishop);unsigned bits=std::popcount(mask);entries[sq]={mask,magics[sq],64-bits,(unsigned)total,1u<<bits};total+=1u<<bits;}
 table.assign(total,0);
 for(int sq=0;sq<64;++sq){const auto&e=entries[sq];std::vector<uint8_t> used(e.size,0);
  for(unsigned i=0;i<e.size;++i){U64 occ=subsetOccupancy(i,e.mask);unsigned idx=(unsigned)((occ*e.magic)>>e.shift);U64 attacks=rayAttacks(sq,occ,bishop);
   if(used[idx]&&table[e.offset+idx]!=attacks)throw "invalid magic bitboard constant";
   used[idx]=1;table[e.offset+idx]=attacks;
  }
 }
}
inline void init(){
 for(int sq=0;sq<64;++sq){int f=sq&7,r=sq>>3;
  for(int df=-2;df<=2;++df)for(int dr=-2;dr<=2;++dr){
   if(std::abs(df)*std::abs(dr)!=2)continue;
   int nf=f+df,nr=r+dr;if(nf>=0&&nf<8&&nr>=0&&nr<8)knight[sq]|=U64(1)<<(nr*8+nf);
  }
  for(int df=-1;df<=1;++df)for(int dr=-1;dr<=1;++dr){
   if(df==0&&dr==0)continue;
   int nf=f+df,nr=r+dr;if(nf>=0&&nf<8&&nr>=0&&nr<8)king[sq]|=U64(1)<<(nr*8+nf);
  }
 }
 buildSlider(false);buildSlider(true);
}
inline U64 rookAttacks(int sq,U64 occ){const auto&e=rookEntry[sq];unsigned i=(unsigned)(((occ&e.mask)*e.magic)>>e.shift);return rookTable[e.offset+i];}
inline U64 bishopAttacks(int sq,U64 occ){const auto&e=bishopEntry[sq];unsigned i=(unsigned)(((occ&e.mask)*e.magic)>>e.shift);return bishopTable[e.offset+i];}
inline bool selfTest(){
 for(int sq=0;sq<64;++sq){
  int f=sq&7,r=sq>>3;U64 expectedKnight=0,expectedKing=0;
  for(int df=-2;df<=2;++df)for(int dr=-2;dr<=2;++dr){if(std::abs(df)*std::abs(dr)!=2)continue;int nf=f+df,nr=r+dr;if(nf>=0&&nf<8&&nr>=0&&nr<8)expectedKnight|=U64(1)<<(nr*8+nf);}
  for(int df=-1;df<=1;++df)for(int dr=-1;dr<=1;++dr){if(df==0&&dr==0)continue;int nf=f+df,nr=r+dr;if(nf>=0&&nf<8&&nr>=0&&nr<8)expectedKing|=U64(1)<<(nr*8+nf);}
  if(knight[sq]!=expectedKnight||king[sq]!=expectedKing)return false;
  const auto& re=rookEntry[sq];for(unsigned i=0;i<re.size;++i){U64 o=subsetOccupancy(i,re.mask);if(rookAttacks(sq,o)!=rayAttacks(sq,o,false))return false;}
  const auto& be=bishopEntry[sq];for(unsigned i=0;i<be.size;++i){U64 o=subsetOccupancy(i,be.mask);if(bishopAttacks(sq,o)!=rayAttacks(sq,o,true))return false;}
 }
 return true;
}
}
