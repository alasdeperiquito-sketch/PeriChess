#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cctype>
#include <cstdlib>
#include <functional>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <memory>
#include <mutex>
#include <random>
#include <sstream>
#include <string>
#include <thread>
#include <tuple>
#include <vector>
#include "bitboards.hpp"
#if __has_include("nnue_embedded.hpp")
#include "nnue_embedded.hpp"
#endif

namespace {
constexpr int INF=32000, MATE=30000, MAX_PLY=128;
constexpr const char* START_FEN="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
struct Move { int from=-1,to=-1; char promotion=0; bool ep=false,castle=false; };
struct Position { std::array<char,128> b{}; std::array<uint64_t,12> bb{}; std::array<std::array<float,64>,2> nnueAcc{}; uint32_t nnueVersion=0; bool nnueAccValid=false; int baseMG=0,baseEG=0,phase=0; int side=1,castle=15,ep=-1,half=0,full=1; };
void initNNUEAccumulator(Position&);
void updateNNUEAccumulator(Position&,const Position&,const Move&);
int color(char p){return !p?0:(std::isupper((unsigned char)p)?1:-1);}
char lower(char p){return (char)std::tolower((unsigned char)p);}
bool valid(int s){return s>=0&&s<128&&!(s&0x88);}
int fileOf(int s){return s&7;} int rankOf(int s){return s>>4;}
int bbIndex(char p){const std::string order="PNBRQKpnbrqk";auto i=order.find(p);return i==std::string::npos?-1:(int)i;}
uint64_t bbSquare(int s){return uint64_t(1)<<(rankOf(s)*8+fileOf(s));}
int basePieceValue(char p){switch(lower(p)){case'p':return 100;case'n':return 320;case'b':return 335;case'r':return 500;case'q':return 900;default:return 0;}}
int basePhase(char p){switch(lower(p)){case'n':case'b':return 1;case'r':return 2;case'q':return 4;default:return 0;}}
int pieceBaseMG(char p,int sq){int c=color(p),f=sq&7,r=sq>>4,rr=c==1?r:7-r,center=14-(std::abs(2*f-7)+std::abs(2*r-7));int v=c*basePieceValue(p);char t=lower(p);if(t=='p')v+=c*(rr*7+center/3);else if(t=='n')v+=c*(center*5-((rr==0||rr==7)?12:0));else if(t=='b')v+=c*(center*3);else if(t=='r'){if(rr==6)v+=c*18;}else if(t=='q')v+=c*center;else if(t=='k')v-=c*(center*3);return v;}
int pieceBaseEG(char p,int sq){int c=color(p),f=sq&7,r=sq>>4,rr=c==1?r:7-r,center=14-(std::abs(2*f-7)+std::abs(2*r-7));int v=c*basePieceValue(p);char t=lower(p);if(t=='p')v+=c*(rr*13+center/2);else if(t=='n')v+=c*(center*4);else if(t=='b')v+=c*(center*4);else if(t=='r'){if(rr==6)v+=c*25;}else if(t=='q')v+=c*(center*2);else if(t=='k')v+=c*(center*7);return v;}
int recomputeBaseMG(const Position&p){int v=0;for(int s=0;s<128;++s)if(valid(s)&&p.b[s])v+=pieceBaseMG(p.b[s],s);return v;}
int recomputeBaseEG(const Position&p){int v=0;for(int s=0;s<128;++s)if(valid(s)&&p.b[s])v+=pieceBaseEG(p.b[s],s);return v;}
int recomputePhase(const Position&p){int v=0;for(int s=0;s<128;++s)if(valid(s)&&p.b[s])v+=basePhase(p.b[s]);return v;}
std::string sqName(int s){std::string x="a1";x[0]=char('a'+fileOf(s));x[1]=char('1'+rankOf(s));return x;}
int parseSq(const std::string&s){if(s.size()!=2||s[0]<'a'||s[0]>'h'||s[1]<'1'||s[1]>'8')return -1;return(s[1]-'1')*16+s[0]-'a';}
bool loadFen(Position&p,const std::string&fen){
 p=Position{};p.castle=0;std::istringstream in(fen);std::string place,stm,rights,ep;
 if(!(in>>place>>stm>>rights>>ep))return false;int r=7,f=0;
 for(char c:place){if(c=='/'){if(f!=8||r==0)return false;--r;f=0;}else if(c>='1'&&c<='8'){f+=c-'0';if(f>8)return false;}else if(std::string("pnbrqkPNBRQK").find(c)!=std::string::npos){if(f>=8)return false;p.b[r*16+f++]=c;}else return false;}
 if(r!=0||f!=8)return false;if(stm=="w")p.side=1;else if(stm=="b")p.side=-1;else return false;
 if(rights!="-")for(char c:rights){if(c=='K')p.castle|=1;else if(c=='Q')p.castle|=2;else if(c=='k')p.castle|=4;else if(c=='q')p.castle|=8;else return false;}
 if(ep!="-"){p.ep=parseSq(ep);if(p.ep<0)return false;}in>>p.half>>p.full;
 int wk=0,bk=0;p.bb.fill(0);p.baseMG=p.baseEG=p.phase=0;for(int s=0;s<128;++s)if(valid(s)&&p.b[s]){wk+=p.b[s]=='K';bk+=p.b[s]=='k';p.bb[bbIndex(p.b[s])]|=bbSquare(s);p.baseMG+=pieceBaseMG(p.b[s],s);p.baseEG+=pieceBaseEG(p.b[s],s);p.phase+=basePhase(p.b[s]);}if(wk!=1||bk!=1)return false;initNNUEAccumulator(p);return true;
}
int kingSq(const Position&p,int side){for(int s=0;s<128;++s)if(valid(s)&&p.b[s]==(side==1?'K':'k'))return s;return -1;}
bool attacked(const Position&p,int t,int by){
 const int sq=rankOf(t)*8+fileOf(t),f=sq&7,r=sq>>3;
 uint64_t occ=0;for(uint64_t pieces:p.bb)occ|=pieces;
 uint64_t pawnSources=0;
 if(by==1){if(r>0&&f>0)pawnSources|=uint64_t(1)<<(sq-9);if(r>0&&f<7)pawnSources|=uint64_t(1)<<(sq-7);}
 else{if(r<7&&f>0)pawnSources|=uint64_t(1)<<(sq+7);if(r<7&&f<7)pawnSources|=uint64_t(1)<<(sq+9);}
 const int pawnIndex=by==1?0:6,knightIndex=by==1?1:7,bishopIndex=by==1?2:8,rookIndex=by==1?3:9,queenIndex=by==1?4:10,kingIndex=by==1?5:11;
 if(p.bb[pawnIndex]&pawnSources)return true;
 if(p.bb[knightIndex]&PeriBitboards::knight[sq])return true;
 if(p.bb[kingIndex]&PeriBitboards::king[sq])return true;
 if(PeriBitboards::bishopAttacks(sq,occ)&(p.bb[bishopIndex]|p.bb[queenIndex]))return true;
 if(PeriBitboards::rookAttacks(sq,occ)&(p.bb[rookIndex]|p.bb[queenIndex]))return true;
 return false;
}
bool check(const Position&p,int side){int k=kingSq(p,side);return k<0||attacked(p,k,-side);}
Position play(const Position&p,const Move&m){
 Position n=p;char pc=n.b[m.from],cap=n.b[m.to];n.b[m.from]=0;n.b[m.to]=m.promotion?(p.side==1?(char)std::toupper((unsigned char)m.promotion):m.promotion):pc;
 if(m.ep)n.b[m.to-p.side*16]=0;
 if(m.castle){if(m.to>m.from){n.b[m.from+1]=n.b[m.from+3];n.b[m.from+3]=0;}else{n.b[m.from-1]=n.b[m.from-4];n.b[m.from-4]=0;}}
 if(pc=='K')n.castle&=~3;if(pc=='k')n.castle&=~12;
 if(m.from==0||m.to==0)n.castle&=~2;if(m.from==7||m.to==7)n.castle&=~1;if(m.from==112||m.to==112)n.castle&=~8;if(m.from==119||m.to==119)n.castle&=~4;
 n.ep=-1;if(lower(pc)=='p'&&std::abs(m.to-m.from)==32)n.ep=(m.to+m.from)/2;
 n.half=(lower(pc)=='p'||cap||m.ep)?0:p.half+1;if(p.side==-1)++n.full;n.side=-p.side;
 n.bb=p.bb;n.baseMG=p.baseMG-pieceBaseMG(pc,m.from);n.baseEG=p.baseEG-pieceBaseEG(pc,m.from);n.phase=p.phase-basePhase(pc);const uint64_t fromBit=bbSquare(m.from),toBit=bbSquare(m.to);n.bb[bbIndex(pc)]&=~fromBit;
 if(cap){n.bb[bbIndex(cap)]&=~toBit;n.baseMG-=pieceBaseMG(cap,m.to);n.baseEG-=pieceBaseEG(cap,m.to);n.phase-=basePhase(cap);}
 if(m.ep){const int captured=m.to-p.side*16;const char epPawn=p.side==1?'p':'P';n.bb[bbIndex(epPawn)]&=~bbSquare(captured);n.baseMG-=pieceBaseMG(epPawn,captured);n.baseEG-=pieceBaseEG(epPawn,captured);}
 const char placed=m.promotion?(p.side==1?(char)std::toupper((unsigned char)m.promotion):m.promotion):pc;
 n.bb[bbIndex(placed)]|=toBit;n.baseMG+=pieceBaseMG(placed,m.to);n.baseEG+=pieceBaseEG(placed,m.to);n.phase+=basePhase(placed);
 if(m.castle){const int rookFrom=m.to>m.from?m.from+3:m.from-4;const int rookTo=m.to>m.from?m.from+1:m.from-1;const char rook=p.side==1?'R':'r';n.bb[bbIndex(rook)]&=~bbSquare(rookFrom);n.bb[bbIndex(rook)]|=bbSquare(rookTo);n.baseMG-=pieceBaseMG(rook,rookFrom);n.baseEG-=pieceBaseEG(rook,rookFrom);n.baseMG+=pieceBaseMG(rook,rookTo);n.baseEG+=pieceBaseEG(rook,rookTo);}
 updateNNUEAccumulator(n,p,m);return n;
}
void pawnAdd(std::vector<Move>&v,int a,int b,bool ep=false){if(rankOf(b)==0||rankOf(b)==7)for(char c:std::string("qrbn"))v.push_back({a,b,c,ep,false});else v.push_back({a,b,0,ep,false});}
std::vector<Move> pseudo(const Position&p){
 uint64_t occupancy=0;for(uint64_t pieces:p.bb)occupancy|=pieces;
 std::vector<Move>v;for(int a=0;a<128;++a){if(!valid(a)){a+=7;continue;}char pc=p.b[a];if(!pc||color(pc)!=p.side)continue;char t=lower(pc);
 if(t=='p'){int d=p.side*16,b=a+d;if(valid(b)&&!p.b[b]){pawnAdd(v,a,b);int c=a+2*d;if(rankOf(a)==(p.side==1?1:6)&&!p.b[c])v.push_back({a,c});}for(int df:{-1,1}){int c=a+d+df;if(valid(c)&&((p.b[c]&&color(p.b[c])==-p.side)||c==p.ep)){if(c==p.ep)pawnAdd(v,a,c,true);else pawnAdd(v,a,c);}}continue;}
 if(t=='n'||t=='k'||t=='b'||t=='r'||t=='q'){
  const int sq=rankOf(a)*8+fileOf(a);uint64_t targets=0;
  if(t=='n')targets=PeriBitboards::knight[sq];
  else if(t=='k')targets=PeriBitboards::king[sq];
  else if(t=='b'||t=='q')targets|=PeriBitboards::bishopAttacks(sq,occupancy);
  if(t=='r'||t=='q')targets|=PeriBitboards::rookAttacks(sq,occupancy);
  while(targets){const int dst=std::countr_zero(targets);targets&=targets-1;const int b=(dst/8)*16+(dst%8);if(color(p.b[b])!=p.side&&lower(p.b[b])!='k')v.push_back({a,b});}
 }
 if(t=='k'&&a==(p.side==1?4:116)&&!check(p,p.side)){int ks=p.side==1?1:4,qs=p.side==1?2:8;char rook=p.side==1?'R':'r';if((p.castle&ks)&&p.b[a+3]==rook&&!p.b[a+1]&&!p.b[a+2]&&!attacked(p,a+1,-p.side)&&!attacked(p,a+2,-p.side))v.push_back({a,a+2,0,false,true});if((p.castle&qs)&&p.b[a-4]==rook&&!p.b[a-1]&&!p.b[a-2]&&!p.b[a-3]&&!attacked(p,a-1,-p.side)&&!attacked(p,a-2,-p.side))v.push_back({a,a-2,0,false,true});}
 }return v;
}
std::vector<Move> legal(const Position&p){std::vector<Move>v;for(auto&m:pseudo(p)){auto n=play(p,m);if(!check(n,p.side))v.push_back(m);}return v;}
std::string uciMove(const Move&m){std::string s=sqName(m.from)+sqName(m.to);if(m.promotion)s+=m.promotion;return s;}
bool applyUciMove(Position&p,const std::string&s){for(auto&m:legal(p))if(uciMove(m)==s){p=play(p,m);return true;}return false;}
int value(char p){switch(lower(p)){case'p':return 100;case'n':return 320;case'b':return 335;case'r':return 500;case'q':return 900;default:return 0;}}
// Static Exchange Evaluation: estimate the material balance of a capture sequence
// on one square. This is used for ordering only; it never vetoes a move.
int staticExchange(const Position& position,const Move& first){
 Position p=play(position,first);
 char captured=first.ep?(position.side==1?'p':'P'):position.b[first.to];
 int gains[32]{}; int depth=0;
 gains[0]=value(captured);
 if(first.promotion)gains[0]+=value(first.promotion)-value('p');
 int target=first.to;
 while(depth<30){
  auto moves=legal(p);
  Move best{}; int least=100000;
  bool found=false;
  for(const Move& m:moves){
   if(m.to!=target)continue;
   char attacker=p.b[m.from]; int cost=value(attacker);
   if(cost<least){least=cost;best=m;found=true;}
  }
  if(!found)break;
  char occupant=p.b[target];
  ++depth;
  gains[depth]=value(occupant)-gains[depth-1];
  p=play(p,best);
 }
 while(depth>0){gains[depth-1]=-std::max(-gains[depth-1],gains[depth]);--depth;}
 return gains[0];
}
// Predict immediate opponent forcing ideas after a candidate move.
// This is a tactical forecast (checks, profitable captures and newly exposed pieces),
// not a guess about a human opponent's psychology.
int predictedOpponentThreatPenalty(const Position& afterOurMove,int ourSide){
 if(afterOurMove.side!=-ourSide)return 0;
 int penalty=0;
 const auto replies=legal(afterOurMove);
 for(const Move& reply:replies){
  const char victim=afterOurMove.b[reply.to];
  if(victim&&color(victim)==ourSide){
   const int see=staticExchange(afterOurMove,reply);
   if(see>penalty)penalty=see;
  }
  const Position next=play(afterOurMove,reply);
  if(check(next,ourSide)){
   const auto evasions=legal(next);
   if(evasions.empty())return MATE/2;
   penalty=std::max(penalty,70);
  }
  // Do not penalize unrelated loose pieces here. The search evaluates the resulting
  // position itself; this probe only records concrete profitable captures and checks.
 }
 return std::min(penalty,MATE/2);
}
uint64_t splitmix(uint64_t&x){uint64_t z=(x+=0x9e3779b97f4a7c15ULL);z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;z=(z^(z>>27))*0x94d049bb133111ebULL;return z^(z>>31);}
struct Zobrist{uint64_t piece[12][128]{},side=0,castle[16]{},ep[128]{};Zobrist(){uint64_t s=0x5045524943484553ULL;for(auto&r:piece)for(auto&x:r)x=splitmix(s);side=splitmix(s);for(auto&x:castle)x=splitmix(s);for(auto&x:ep)x=splitmix(s);}};
Zobrist Z;
int pieceIndex(char p){std::string x="PNBRQKpnbrqk";auto q=x.find(p);return q==std::string::npos?0:(int)q;}
uint64_t hash(const Position&p){uint64_t h=Z.castle[p.castle];for(int s=0;s<128;++s)if(valid(s)&&p.b[s])h^=Z.piece[pieceIndex(p.b[s])][s];if(p.side==-1)h^=Z.side;if(p.ep>=0)h^=Z.ep[p.ep];return h;}
std::vector<uint64_t> gameHistory;
struct NNUE{
 bool loaded=false;uint32_t version=0;std::array<float,768*64> emb{};std::array<float,32*64> hw{};std::array<float,32> hb{};std::array<float,32> ow{};float ob=0;
 bool loadStream(std::istream& f){loaded=false;char magic[8];uint32_t h[4]{};f.read(magic,8);f.read((char*)h,16);if(!f||std::memcmp(magic,"PCNNUE01",8)||h[0]!=1||h[1]!=768||h[2]!=64||h[3]!=32)return false;
 f.read((char*)emb.data(),sizeof(emb));f.read((char*)hw.data(),sizeof(hw));f.read((char*)hb.data(),sizeof(hb));f.read((char*)ow.data(),sizeof(ow));f.read((char*)&ob,sizeof(ob));if(!f)return false;char extra;if(f.read(&extra,1))return false;auto finite=[](const auto& values){return std::all_of(values.begin(),values.end(),[](float x){return std::isfinite(x);});};if(!finite(emb)||!finite(hw)||!finite(hb)||!finite(ow)||!std::isfinite(ob))return false;loaded=true;++version;return true;}
 bool load(const std::string&path){std::ifstream f(path,std::ios::binary);return f&&loadStream(f);}
 bool loadEmbedded(){
#if __has_include("nnue_embedded.hpp")
  const std::string bytes(reinterpret_cast<const char*>(kPeriChessNNUE),kPeriChessNNUESize);
  std::istringstream f(bytes,std::ios::in|std::ios::binary);return loadStream(f);
#else
  loaded=false;return false;
#endif
 }
 int denseEval(const float*a)const{float h[32];for(int i=0;i<32;++i){float z=hb[i];for(int j=0;j<64;++j)z+=hw[i*64+j]*a[j];h[i]=std::max(0.0f,z);}float out=ob;for(int i=0;i<32;++i)out+=ow[i]*h[i];return (int)std::lround(std::tanh(out)*1000.0f);}
 int evalFull(const Position&p)const{float a[64]{};for(int pi=0;pi<12;++pi){uint64_t pieces=p.bb[pi];while(pieces){const int sq=std::countr_zero(pieces);pieces&=pieces-1;const int rel=(p.side==1?pi:(pi<6?pi+6:pi-6));const int featureSq=p.side==1?sq:((7-(sq>>3))*8+(sq&7));const float*r=&emb[(rel*64+featureSq)*64];for(int j=0;j<64;++j)a[j]+=r[j];}}return denseEval(a);}
 int eval(const Position&p)const{return p.nnueAccValid&&p.nnueVersion==version?denseEval(p.nnueAcc[p.side==1?0:1].data()):evalFull(p);}
};
NNUE network;
int nnuePieceIndex(char piece,int perspective){int pi=bbIndex(piece);if(pi<0)return -1;return perspective==1?pi:(pi<6?pi+6:pi-6);}
int nnueFeatureSquare(int sq,int perspective){return perspective==1?((sq>>4)*8+(sq&7)):((7-(sq>>4))*8+(sq&7));}
void nnueAdjust(std::array<float,64>&acc,char piece,int sq,int perspective,float sign){
 if(!network.loaded||!piece||sq<0||!valid(sq))return;int pi=nnuePieceIndex(piece,perspective);int fs=nnueFeatureSquare(sq,perspective);const float*row=&network.emb[(pi*64+fs)*64];for(int j=0;j<64;++j)acc[j]+=sign*row[j];
}
void initNNUEAccumulator(Position&p){
 p.nnueAcc={};p.nnueAccValid=network.loaded;p.nnueVersion=network.version;if(!network.loaded)return;
 for(int sq=0;sq<128;++sq)if(valid(sq)&&p.b[sq])for(int perspective:{1,-1})nnueAdjust(p.nnueAcc[perspective==1?0:1],p.b[sq],sq,perspective,1.0f);
}
void updateNNUEAccumulator(Position&n,const Position&p,const Move&m){
 n.nnueAcc=p.nnueAcc;n.nnueAccValid=p.nnueAccValid;n.nnueVersion=p.nnueVersion;
 if(!network.loaded)return;
 if(!p.nnueAccValid||p.nnueVersion!=network.version){initNNUEAccumulator(n);return;}
 const char moving=p.b[m.from];const char captured=m.ep?(p.side==1?'p':'P'):p.b[m.to];
 const char placed=m.promotion?(p.side==1?(char)std::toupper((unsigned char)m.promotion):m.promotion):moving;
 for(int perspective:{1,-1}){
  auto&acc=n.nnueAcc[perspective==1?0:1];
  nnueAdjust(acc,moving,m.from,perspective,-1.0f);
  if(captured)nnueAdjust(acc,captured,m.ep?m.to-p.side*16:m.to,perspective,-1.0f);
  nnueAdjust(acc,placed,m.to,perspective,1.0f);
  if(m.castle){const int rf=m.to>m.from?m.from+3:m.from-4;const int rt=m.to>m.from?m.from+1:m.from-1;const char rook=p.side==1?'R':'r';nnueAdjust(acc,rook,rf,perspective,-1.0f);nnueAdjust(acc,rook,rt,perspective,1.0f);}
 }
 n.nnueAccValid=true;n.nnueVersion=network.version;
}
bool useNNUE=false;bool threatAnalysis=true;
// Optional human-curated opening book: one line per entry: <hex-zobrist> <uci-move> <weight>.
std::vector<std::tuple<uint64_t,std::string,int>> openingBook;
bool ownBook=false;
bool loadOpeningBook(const std::string& path){
 openingBook.clear();std::ifstream in(path);if(!in)return false;std::string line;
 while(std::getline(in,line)){if(line.empty()||line[0]=='#')continue;std::istringstream row(line);std::string key,move;int weight=1;if(!(row>>key>>move>>weight))continue;
  try{uint64_t k=std::stoull(key,nullptr,16);if(move.size()>=4&&move.size()<=5&&weight>0)openingBook.emplace_back(k,move,weight);}catch(...){}
 }
 return !openingBook.empty();
}
Move findBookMove(const Position& p){
 std::vector<std::pair<Move,int>> choices;uint64_t k=hash(p);auto moves=legal(p);
 for(const auto& entry:openingBook){if(std::get<0>(entry)!=k)continue;for(const Move&m:moves)if(uciMove(m)==std::get<1>(entry))choices.push_back({m,std::get<2>(entry)});}
 if(choices.empty())return{};int total=0;for(auto&x:choices)total+=x.second;static thread_local std::mt19937 rng{0x50455249};std::uniform_int_distribution<int>d(1,total);int pick=d(rng);for(auto&x:choices){pick-=x.second;if(pick<=0)return x.first;}return choices.back().first;
}
int kingSafetyPenalty(const Position&p,int side){
 const int k=kingSq(p,side);
 if(k<0)return 500;
 int penalty=check(p,side)?190:0;
 const int kf=fileOf(k),kr=rankOf(k);
 for(int df=-1;df<=1;++df)for(int dr=-1;dr<=1;++dr){
  if(df==0&&dr==0)continue;
  const int f=kf+df,r=kr+dr;
  if(f<0||f>7||r<0||r>7)continue;
  if(attacked(p,r*16+f,-side))penalty+=17;
 }
 int shelter=0;
 for(int df=-1;df<=1;++df){
  const int f=kf+df,r=kr+side;
  if(f>=0&&f<8&&r>=0&&r<8&&p.b[r*16+f]==(side==1?'P':'p'))++shelter;
  const int file=kf+df;
  if(file<0||file>7)continue;
  bool ownPawnOnFile=false;
  for(int rank=0;rank<8;++rank)if(p.b[rank*16+file]==(side==1?'P':'p'))ownPawnOnFile=true;
  if(!ownPawnOnFile){
   for(int rank=0;rank<8;++rank){
    const int sq=rank*16+file;const char enemy=p.b[sq];
    if(color(enemy)!=-side||(lower(enemy)!='r'&&lower(enemy)!='q'))continue;
    const int step=rank>kr?16:-16;bool clear=true;
    for(int q=k+step;q!=sq;q+=step)if(p.b[q]){clear=false;break;}
    if(clear){penalty+=38;break;}
   }
  }
 }
 penalty+=(3-shelter)*13;
 int nearbyHeavy=0;
 for(int sq=0;sq<128;++sq)if(valid(sq)&&color(p.b[sq])==-side){
  const char t=lower(p.b[sq]);
  if(t!='q'&&t!='r')continue;
  if(std::max(std::abs(fileOf(sq)-kf),std::abs(rankOf(sq)-kr))<=3)
   nearbyHeavy+=t=='q'?16:9;
 }
 penalty+=nearbyHeavy;
 return std::min(penalty,320);
}
int directHangingPenalty(const Position&p,const Move&m){
 const Position child=play(p,m);if(check(child,child.side))return 0;int worst=0;auto replies=legal(child);
 for(const Move&r:replies){if(!(child.b[r.to]||r.ep))continue;const int gain=staticExchange(child,r);if(gain>=150)worst=std::max(worst,gain);}
 return worst?std::min(650,100+worst*3/4):0;
}
bool givesOpponentMateInOne(const Position&p,const Move&m){
 const Position child=play(p,m);auto replies=legal(child);if(replies.empty())return false;
 for(const Move&r:replies){const Position after=play(child,r);if(check(after,p.side)&&legal(after).empty())return true;}
 return false;
}
int evaluate(const Position&p){
 if(useNNUE&&network.loaded)return network.eval(p);
 int mg=p.baseMG,eg=p.baseEG,phase=p.phase;
 int pawns[2][8]{},bishops[2]{},rooksOnFile[2][8]{};
 int king[2]={-1,-1};
 auto sideIndex=[](int c){return c==1?0:1;};
 for(int s=0;s<128;++s)if(valid(s)&&p.b[s]){
  char pc=p.b[s];int c=color(pc),si=sideIndex(c),f=fileOf(s),r=rankOf(s),rr=c==1?r:7-r;
  char t=lower(pc);
  if(t=='p')++pawns[si][f];
  if(t=='b')++bishops[si];
  if(t=='r')++rooksOnFile[si][f];
  
  if(t=='k')king[si]=s;
 }
 for(int si=0;si<2;++si){
  int c=si==0?1:-1;
  if(bishops[si]>=2){mg+=c*32;eg+=c*42;}
  for(int f=0;f<8;++f){
   if(pawns[si][f]>1){mg-=c*14*(pawns[si][f]-1);eg-=c*18*(pawns[si][f]-1);}
   if(pawns[si][f]&&((f==0||pawns[si][f-1]==0)&&(f==7||pawns[si][f+1]==0))){
    mg-=c*12*pawns[si][f];eg-=c*10*pawns[si][f];
   }
  }
  for(int s=0;s<128;++s)if(valid(s)&&p.b[s]&&(lower(p.b[s])=='p')&&color(p.b[s])==c){
   int f=fileOf(s),r=rankOf(s),rr=c==1?r:7-r;bool passed=true;
   for(int df=-1;df<=1;++df)for(int q=0;q<8;++q){
    int nf=f+df;if(nf<0||nf>7)continue;
    int sq=q*16+nf;
    if(color(p.b[sq])==-c&&lower(p.b[sq])=='p'&&(c==1?q>r:q<r))passed=false;
   }
   if(passed){mg+=c*(10+rr*rr*2);eg+=c*(18+rr*rr*5);}
  }
  for(int f=0;f<8;++f)if(rooksOnFile[si][f]){
   bool ownPawn=pawns[si][f]>0,enemyPawn=pawns[1-si][f]>0;
   if(!ownPawn&&!enemyPawn){mg+=c*16;eg+=c*12;}
   else if(!ownPawn){mg+=c*9;eg+=c*7;}
  }
  if(king[si]>=0){
   int kf=fileOf(king[si]),kr=rankOf(king[si]),forward=c==1?1:-1;
   int shelter=0;
   for(int df=-1;df<=1;++df){int nf=kf+df,nr=kr+forward;if(nf>=0&&nf<8&&nr>=0&&nr<8&&color(p.b[nr*16+nf])==c&&lower(p.b[nr*16+nf])=='p')++shelter;}
   mg+=c*shelter*13;
   // Penalize exposed kings: attacked escape squares, missing pawn cover,
   // open files and nearby enemy heavy pieces.
   const int safety=kingSafetyPenalty(p,c);
   mg-=c*safety;
   eg-=c*(safety/2);
  }
 }
 phase=std::min(phase,24);
 int blended=(mg*phase+eg*(24-phase))/24;
 return p.side*blended;
}
bool hasNonPawnMaterial(const Position&p,int side){for(int s=0;s<128;++s)if(valid(s)&&color(p.b[s])==side){char t=lower(p.b[s]);if(t=='n'||t=='b'||t=='r'||t=='q')return true;}return false;}
Position makeNullMove(const Position&p){Position n=p;n.side=-p.side;n.ep=-1;++n.half;if(p.side==-1)++n.full;return n;}
struct TTData{uint64_t key=0;Move best{};int score=0,depth=-1,bound=0;uint8_t generation=0;bool valid=false;};
struct TTEntry{
 std::atomic<uint64_t> sequence{0},data{0},keyXor{0};
 TTEntry()=default;
 TTEntry(const TTEntry&o){sequence.store(o.sequence.load(std::memory_order_relaxed),std::memory_order_relaxed);data.store(o.data.load(std::memory_order_relaxed),std::memory_order_relaxed);keyXor.store(o.keyXor.load(std::memory_order_relaxed),std::memory_order_relaxed);}
 TTEntry& operator=(const TTEntry&o){if(this!=&o){sequence.store(o.sequence.load(std::memory_order_relaxed),std::memory_order_relaxed);data.store(o.data.load(std::memory_order_relaxed),std::memory_order_relaxed);keyXor.store(o.keyXor.load(std::memory_order_relaxed),std::memory_order_relaxed);}return *this;}
 static uint64_t pack(const TTData&v){
  auto promo=[](char p)->uint64_t{switch(std::tolower((unsigned char)p)){case 'n':return 1;case 'b':return 2;case 'r':return 3;case 'q':return 4;default:return 0;}};
  uint64_t x=(uint64_t)(v.best.from&127)|((uint64_t)(v.best.to&127)<<7)|(promo(v.best.promotion)<<14)|((uint64_t)v.best.ep<<18)|((uint64_t)v.best.castle<<19);
  x|=((uint64_t)(uint16_t)(int16_t)std::clamp(v.score,-32768,32767)<<20);
  x|=((uint64_t)std::clamp(v.depth,0,255)<<36)|((uint64_t)(v.bound&3)<<44)|((uint64_t)v.generation<<46)|((uint64_t)v.valid<<54);
  return x;
 }
 static TTData unpack(uint64_t x,uint64_t k){
  TTData v;v.key=k;v.best.from=(int)(x&127);v.best.to=(int)((x>>7)&127);
  switch((x>>14)&15){case 1:v.best.promotion='n';break;case 2:v.best.promotion='b';break;case 3:v.best.promotion='r';break;case 4:v.best.promotion='q';break;default:v.best.promotion=0;}
  v.best.ep=((x>>18)&1)!=0;v.best.castle=((x>>19)&1)!=0;
  v.score=(int)(int16_t)((x>>20)&0xffff);v.depth=(int)((x>>36)&255);v.bound=(int)((x>>44)&3);v.generation=(uint8_t)((x>>46)&255);v.valid=((x>>54)&1)!=0;return v;
 }
 bool snapshot(uint64_t&d,uint64_t&kx)const{
  const uint64_t before=sequence.load(std::memory_order_acquire);
  if(before&1u)return false;
  d=data.load(std::memory_order_relaxed);
  kx=keyXor.load(std::memory_order_relaxed);
  const uint64_t after=sequence.load(std::memory_order_acquire);
  return before==after&&!(after&1u);
 }
 bool read(uint64_t wanted,TTData&out)const{
  uint64_t d=0,kx=0;
  if(!snapshot(d,kx)||!d||kx!=(wanted^d))return false;
  out=unpack(d,wanted);return out.valid;
 }
 TTData readAny()const{
  uint64_t d=0,kx=0;
  if(!snapshot(d,kx)||!d)return{};
  return unpack(d,kx^d);
 }
 void store(uint64_t key,const TTData&v){
  uint64_t expected=sequence.load(std::memory_order_relaxed);
  for(;;){
   if(expected&1u){expected=sequence.load(std::memory_order_relaxed);continue;}
   if(sequence.compare_exchange_weak(expected,expected+1,std::memory_order_acquire,std::memory_order_relaxed))break;
  }
  const uint64_t d=pack(v);
  data.store(d,std::memory_order_relaxed);
  keyXor.store(key^d,std::memory_order_relaxed);
  sequence.store(expected+2,std::memory_order_release);
 }
};
// A two-atomic XOR signature rejects mixed key/data reads without locking search threads.
std::vector<TTEntry> globalTT;uint8_t currentGeneration=0;
std::mutex outputMutex;
struct Searcher{
 std::vector<TTEntry>&tt;std::array<std::array<Move,2>,MAX_PLY>killers{};int history[2][128][128]{};std::atomic<bool>&stop;std::chrono::steady_clock::time_point deadline{};bool timed=false;uint64_t nodes=0,nodeLimit=0;Move rootBest{};std::vector<uint64_t> repetition;uint8_t generation=0;std::atomic<uint32_t>* sharedRootHint=nullptr;std::atomic<uint64_t>* sharedNodes=nullptr;
 explicit Searcher(size_t mb,std::vector<TTEntry>& table,std::atomic<bool>&s,uint64_t limit,const std::vector<uint64_t>& prior,uint8_t gen,std::atomic<uint32_t>* hint,std::atomic<uint64_t>* nodeCounter):tt(table),stop(s),nodeLimit(limit),repetition(prior),generation(gen),sharedRootHint(hint),sharedNodes(nodeCounter){size_t entries=std::max<size_t>(4,(mb*1024*1024/sizeof(TTEntry)/4)*4);if(tt.size()!=entries)tt.assign(entries,TTEntry{});}
 bool stopped(){if(stop.load())return true;if(nodeLimit&&(sharedNodes?sharedNodes->load(std::memory_order_relaxed):nodes)>=nodeLimit){stop.store(true);return true;}if(timed&&((nodes&2047)==0)&&std::chrono::steady_clock::now()>=deadline){stop.store(true);return true;}return false;}
 bool repeated(uint64_t k)const{return std::count(repetition.begin(),repetition.end(),k)>=2;}
 int moveSafetyPenalty(const Position&p,const Move&m) const {
  if(p.b[m.to]||m.ep||m.promotion)return 0;
  Position child=play(p,m);char moved=child.b[m.to];
  if(!attacked(child,m.to,-p.side))return 0;
  // Ordering hint only: search still decides whether a seemingly loose move is tactically sound.
  const int defended=attacked(child,m.to,p.side)?1:0;
  return defended?value(moved)*2:value(moved)*5+180;
 }
 int scoreMove(const Position&p,const Move&m,const Move&ttm,int ply){
  if(m.from==ttm.from&&m.to==ttm.to&&m.promotion==ttm.promotion)return 2000000;
  char victim=p.b[m.to];
  if(m.ep)victim=p.side==1?'p':'P';
  const bool capture=victim!=0;
  if(m.promotion)return 1500000+value(m.promotion)*8+(capture?value(victim)*16-value(p.b[m.from]):0);
  // MVV-LVA: prefer captures of valuable pieces by the least valuable attacker.
  if(capture){
   const int see=staticExchange(p,m);
   const int mvvLva=value(victim)*16-value(p.b[m.from]);
   // Losing captures remain searchable, but are ordered behind sound captures and forcing quiet moves.
   return (see<0?600000:1200000)+mvvLva+see*16;
  }
  if(ply<MAX_PLY){
   for(int k=0;k<2;++k)
    if(killers[ply][k].from==m.from&&killers[ply][k].to==m.to)return 900000-k;
  }
  if(!capture&&!m.promotion&&ply<4){const Position child=play(p,m);if(check(child,-p.side))return 1050000+history[p.side==1?0:1][m.from][m.to];}
  return history[p.side==1?0:1][m.from][m.to]-moveSafetyPenalty(p,m)*8;
 }
 int qsearch(const Position&p,int alpha,int beta,int ply){if(ply>=MAX_PLY-1)return evaluate(p);if(stopped())return 0;++nodes;if(sharedNodes)sharedNodes->fetch_add(1,std::memory_order_relaxed);uint64_t key=hash(p);if(repeated(key))return 0;repetition.push_back(key);struct PopQ{std::vector<uint64_t>&v;~PopQ(){v.pop_back();}} pop{repetition};bool chk=check(p,p.side);int stand=chk?-INF:evaluate(p);if(!chk){if(stand>=beta)return beta;if(stand>alpha)alpha=stand;}auto ms=legal(p);if(ms.empty())return chk?-MATE+ply:0;if(!chk)ms.erase(std::remove_if(ms.begin(),ms.end(),[&](const Move&m){const bool capture=m.ep||p.b[m.to];const bool promotion=m.promotion!=0;const bool boundedQuietCheck=ply<4&&!capture&&!promotion&&check(play(p,m),-p.side);return !capture&&!promotion&&!boundedQuietCheck;}),ms.end());std::stable_sort(ms.begin(),ms.end(),[&](const Move&a,const Move&b){return scoreMove(p,a,{},ply)>scoreMove(p,b,{},ply);});for(auto&m:ms){Position child=play(p,m);const bool capture=m.ep||p.b[m.to];if(!chk&&capture&&!m.promotion&&!check(child,-p.side)&&staticExchange(p,m)<0)continue;int sc=-qsearch(child,-beta,-alpha,ply+1);if(sc>=beta)return beta;if(sc>alpha)alpha=sc;}return alpha;}
 int search(const Position&p,int depth,int alpha,int beta,int ply,bool allowNull=true){
  if(stopped())return 0;
  ++nodes;if(sharedNodes)sharedNodes->fetch_add(1,std::memory_order_relaxed);
  if(p.half>=100)return 0;
  if(ply>=MAX_PLY-1)return evaluate(p);
  if(depth<=0)return qsearch(p,alpha,beta,ply);
  uint64_t repKey=hash(p);
  if(repeated(repKey))return 0;
  repetition.push_back(repKey);
  struct PopS{std::vector<uint64_t>&v;~PopS(){v.pop_back();}} pop{repetition};
  uint64_t key=repKey^((uint64_t)std::min(p.half,100)*0x9e3779b97f4a7c15ULL);
  bool chk=check(p,p.side);
  if(chk)++depth;
  // Mate-distance pruning avoids searching scores beyond the closest possible mate.
  alpha=std::max(alpha,-MATE+ply);
  beta=std::min(beta,MATE-ply-1);
  if(alpha>=beta)return alpha;
  const int originalAlpha=alpha;
  const size_t clusterCount=std::max<size_t>(1,tt.size()/4);
  const size_t clusterBase=(key%clusterCount)*4;
  size_t selectedIndex=clusterBase;bool selectedMatch=false;int worstQuality=1000000;
  for(size_t i=0;i<4;++i){
   const size_t idx=clusterBase+i;TTData candidate;
   if(tt[idx].read(key,candidate)){selectedIndex=idx;selectedMatch=true;break;}
   const TTData any=tt[idx].readAny();
   if(!any.valid){selectedIndex=idx;worstQuality=-1000000;break;}
   const int age=(uint8_t)(generation-any.generation);
   const int quality=any.depth-age*8;
   if(quality<worstQuality){worstQuality=quality;selectedIndex=idx;}
  }
  TTData entryData;const bool entryMatch=tt[selectedIndex].read(key,entryData);
  Move ttMove{};
  if(entryMatch){
   ttMove=entryData.best;
   int cached=entryData.score;
   if(cached>MATE-1000)cached-=ply;else if(cached< -MATE+1000)cached+=ply;
   if(entryData.depth>=depth){
    if(entryData.bound==0)return cached;
    if(entryData.bound==1&&cached<=alpha)return cached;
    if(entryData.bound==2&&cached>=beta)return cached;
   }
  }
  const int staticEval=chk?-INF:evaluate(p);
  if(!chk&&depth<=3&&beta<MATE-1000&&staticEval-110*depth>=beta)return staticEval;
  // Conservative null-move pruning: disabled in check, at shallow depth, and in pawn-only endings.
  if(allowNull&&!chk&&depth>=3&&p.half<90&&beta<MATE-1000&&staticEval>=beta&&hasNonPawnMaterial(p,p.side)){
   const Position nullPosition=makeNullMove(p);
   const int reduction=2+depth/4;
   const int nullScore=-search(nullPosition,depth-1-reduction,-beta,-beta+1,ply+1,false);
   if(stopped())return 0;
   if(nullScore>=beta)return nullScore;
  }
  auto ms=legal(p);
  if(ms.empty())return chk?-MATE+ply:0;
  std::stable_sort(ms.begin(),ms.end(),[&](const Move&a,const Move&b){
   return scoreMove(p,a,ttMove,ply)>scoreMove(p,b,ttMove,ply);
  });
  int best=-INF;
  Move bestMove=ms[0];
  int searched=0;
  for(const Move&m:ms){
   const bool capture=p.b[m.to]!=0||m.ep;
   const bool quiet=!capture&&!m.promotion;
   if(!chk&&searched>0&&depth<=2&&quiet&&staticEval+120*depth<=alpha)continue;
   const Position child=play(p,m);
   int score;
   if(searched==0){
    score=-search(child,depth-1,-beta,-alpha,ply+1);
   }else{
    int reduction=0;
    if(!chk&&depth>=3&&searched>=3&&quiet){
     reduction=1;
     if(depth>=6&&searched>=6)reduction=2;
     reduction=std::min(reduction,std::max(0,depth-2));
    }
    score=-search(child,depth-1-reduction,-alpha-1,-alpha,ply+1);
    if(!stopped()&&reduction>0&&score>alpha)
     score=-search(child,depth-1,-alpha-1,-alpha,ply+1);
    if(!stopped()&&score>alpha&&score<beta)
     score=-search(child,depth-1,-beta,-alpha,ply+1);
   }
   if(stopped())return 0;
   ++searched;
   if(score>best){best=score;bestMove=m;}
   if(score>alpha)alpha=score;
   if(alpha>=beta){
    if(quiet&&ply<MAX_PLY){
     killers[ply][1]=killers[ply][0];
     killers[ply][0]=m;
     int&h=history[p.side==1?0:1][m.from][m.to];
     h=std::min(1000000,h+depth*depth);
    }
    break;
   }
  }
  if(searched==0)best=staticEval;
  const TTData latest=tt[selectedIndex].readAny();
  const int entryAge=(uint8_t)(generation-latest.generation);
  const int replacementMargin=entryAge>1?8:2;
  if(entryMatch||!latest.valid||depth>=latest.depth-replacementMargin){
   int stored=best;
   if(stored>MATE-1000)stored+=ply;else if(stored< -MATE+1000)stored-=ply;
   TTData value;value.key=key;value.best=bestMove;value.score=stored;value.depth=depth;
   value.bound=(best<=originalAlpha?1:(best>=beta?2:0));value.generation=generation;value.valid=true;
   tt[selectedIndex].store(key,value);
  }
  return best;
 }
 Move run(const Position&p,int maxDepth,int moveTime,int wtime,int btime,int winc,int binc,int movestogo,bool infinite,bool report=true,Move preferredRoot={},bool forecast=true,bool restrictRoot=false){
  auto root=legal(p);
  if(restrictRoot&&preferredRoot.from>=0){root.erase(std::remove_if(root.begin(),root.end(),[&](const Move&m){return m.from!=preferredRoot.from||m.to!=preferredRoot.to||m.promotion!=preferredRoot.promotion;}),root.end());}
  if(root.empty())return{};
  rootBest=preferredRoot.from>=0?preferredRoot:root[0];
  timed=false;
  if(moveTime>0){
   timed=true;
   deadline=std::chrono::steady_clock::now()+std::chrono::milliseconds(moveTime);
  }else if(!infinite&&(wtime>=0||btime>=0)){
   int remaining=p.side==1?wtime:btime;
   int increment=p.side==1?winc:binc;
   if(remaining>=0){
    int budget=std::max(10,remaining/(movestogo>0?movestogo:30)+increment*3/4);
    budget=std::min(budget,std::max(10,remaining/3));
    timed=true;
    deadline=std::chrono::steady_clock::now()+std::chrono::milliseconds(budget);
   }
  }
  // Root Validator vetoes only moves that demonstrably allow immediate checkmate.
  std::vector<Move> rootVetoes;
  if(report){auto candidates=root;std::stable_sort(candidates.begin(),candidates.end(),[&](const Move&a,const Move&b){return scoreMove(p,a,rootBest,0)>scoreMove(p,b,rootBest,0);});const size_t verifyCount=std::min<size_t>(12,candidates.size());for(size_t i=0;i<verifyCount&&!stopped();++i)if(givesOpponentMateInOne(p,candidates[i]))rootVetoes.push_back(candidates[i]);if(rootVetoes.size()>=root.size())rootVetoes.clear();}
  auto rootVetoed=[&](const Move&m){return std::any_of(rootVetoes.begin(),rootVetoes.end(),[&](const Move&v){return v.from==m.from&&v.to==m.to&&v.promotion==m.promotion;});};
  std::vector<std::pair<Move,int>> rootThreats;
  // Cheap SEE-based hanging-piece scan covers every root move; expensive threat
  // forecasting stays bounded to the best eight candidates.
  if(report&&threatAnalysis){rootThreats.reserve(root.size());for(const Move&m:root){if(stopped())break;const int direct=directHangingPenalty(p,m);if(direct>0)rootThreats.push_back({m,direct});}}
  if(forecast&&threatAnalysis){
   auto forecastCandidates=root;
   std::stable_sort(forecastCandidates.begin(),forecastCandidates.end(),[&](const Move&a,const Move&b){return scoreMove(p,a,rootBest,0)>scoreMove(p,b,rootBest,0);});
   const size_t forecastLimit=std::min<size_t>(8,forecastCandidates.size());
   for(size_t i=0;i<forecastLimit;++i){
    if(stopped())break;const Move&m=forecastCandidates[i];
    const int predicted=predictedOpponentThreatPenalty(play(p,m),p.side);
    auto found=std::find_if(rootThreats.begin(),rootThreats.end(),[&](const auto&x){return x.first.from==m.from&&x.first.to==m.to&&x.first.promotion==m.promotion;});
    if(found==rootThreats.end()){if(predicted>0)rootThreats.push_back({m,predicted});}
    else found->second=std::max(found->second,predicted);
   }
  }
  auto threatFor=[&](const Move& m){
   for(const auto& item:rootThreats)
    if(item.first.from==m.from&&item.first.to==m.to&&item.first.promotion==m.promotion)return item.second;
   return 0;
  };
  uint64_t rootKey=hash(p);
  if(!repetition.empty()&&repetition.back()==rootKey)repetition.pop_back();
  repetition.push_back(rootKey);
  int previousScore=0;
  bool havePrevious=false;
  for(int d=1;d<=maxDepth&&!stopped();++d){
   int delta=28;
   int alpha=havePrevious?std::max(-INF,previousScore-delta):-INF;
   int beta=havePrevious?std::min(INF,previousScore+delta):INF;
   while(!stopped()){
    auto ordered=root;
    Move coordinatorHint{};
    if(sharedRootHint){uint32_t raw=sharedRootHint->load(std::memory_order_relaxed);if(raw&0x80000000u){coordinatorHint.from=(int)(raw&127u);coordinatorHint.to=(int)((raw>>7)&127u);coordinatorHint.promotion=(char)((raw>>14)&255u);}}
    std::stable_sort(ordered.begin(),ordered.end(),[&](const Move&a,const Move&b){
     auto score=[&](const Move&m){int v=scoreMove(p,m,rootBest,0)-threatFor(m)*4;if(coordinatorHint.from==m.from&&coordinatorHint.to==m.to&&coordinatorHint.promotion==m.promotion)v+=1800000;return v;};
     return score(a)>score(b);
    });
    int rootAlpha=alpha;
    int best=-INF;
    Move candidate=rootBest;
    int searched=0;
    for(const Move&m:ordered){
     if(rootVetoed(m))continue;
     const Position child=play(p,m);
     int score;
     if(searched==0)score=-search(child,d-1,-beta,-rootAlpha,1);
     else{
      score=-search(child,d-1,-rootAlpha-1,-rootAlpha,1);
      if(!stopped()&&score>rootAlpha&&score<beta)
       score=-search(child,d-1,-beta,-rootAlpha,1);
     }
     if(stopped())break;
     // Keep the searched score untouched: a post-search penalty must never feed
     // rootAlpha, because later PVS null-window searches require a true search bound.
     ++searched;
     if(score>best){best=score;candidate=m;}
     if(score>rootAlpha)rootAlpha=score;
    }
    if(stopped())break;
    if(best<=alpha&&alpha>-INF){delta*=2;alpha=std::max(-INF,best-delta);continue;}
    if(best>=beta&&beta<INF){delta*=2;beta=std::min(INF,best+delta);continue;}
    rootBest=candidate;
    if(sharedRootHint){uint32_t raw=0x80000000u|(uint32_t)candidate.from|((uint32_t)candidate.to<<7)|((uint32_t)(unsigned char)candidate.promotion<<14);sharedRootHint->store(raw,std::memory_order_relaxed);}
    previousScore=best;
    havePrevious=true;
    auto elapsed=std::max<long long>(1,std::chrono::duration_cast<std::chrono::milliseconds>(
      std::chrono::steady_clock::now()-started).count());
    {
     if(report){std::lock_guard<std::mutex>g(outputMutex);
     const uint64_t reportedNodes=sharedNodes?sharedNodes->load(std::memory_order_relaxed):nodes;const uint64_t nps=reportedNodes*1000ULL/(uint64_t)elapsed;
     std::cout<<"info depth "<<d<<" score cp "<<best<<" nodes "<<reportedNodes
              <<" time "<<elapsed<<" nps "<<nps<<" pv "<<uciMove(rootBest)<<std::endl;}
    }
    break;
   }
  }
  return rootBest;
 }
 std::chrono::steady_clock::time_point started;
};
bool nnueAccumulatorSelfTest(){
 if(!network.loaded)return false;Position p;if(!loadFen(p,START_FEN))return false;uint64_t rng=0x9e3779b97f4a7c15ULL;
 for(int ply=0;ply<1200;++ply){if(!p.nnueAccValid||p.nnueVersion!=network.version)return false;const int incremental=network.eval(p),full=network.evalFull(p);if(std::abs(incremental-full)>2){std::cerr<<"NNUE_ACC_MISMATCH ply="<<ply<<" side="<<p.side<<" incremental="<<incremental<<" full="<<full<<" version="<<p.nnueVersion<<"/"<<network.version<<std::endl;return false;}auto ms=legal(p);if(ms.empty()){if(!loadFen(p,START_FEN))return false;continue;}rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;p=play(p,ms[(size_t)(rng%ms.size())]);}return true;
}
bool evalCacheSelfTest(){
 auto validCache=[](const Position&p){return p.baseMG==recomputeBaseMG(p)&&p.baseEG==recomputeBaseEG(p)&&p.phase==recomputePhase(p);};
 const char* fens[]={START_FEN,"r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1","4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1","4k3/P7/8/8/8/8/8/4K3 w - - 0 1","r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"};
 for(const char* fen:fens){Position p;if(!loadFen(p,fen)||!validCache(p))return false;for(const Move&m:legal(p)){Position q=play(p,m);if(!validCache(q))return false;}}
 Position p;if(!loadFen(p,START_FEN))return false;uint64_t rng=0x5eed1234ULL;
 for(int ply=0;ply<600;++ply){if(!validCache(p))return false;auto ms=legal(p);if(ms.empty()){if(!loadFen(p,START_FEN))return false;continue;}rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;p=play(p,ms[(size_t)(rng%ms.size())]);if(!validCache(p))return false;}
 return true;
}
std::atomic<bool> stopSearch{false};std::thread worker;
void stopAndJoin(){if(worker.joinable()){stopSearch.store(true);worker.join();}}
}
int main(int argc,char**argv){
 PeriBitboards::init();
 network.loadEmbedded();
 useNNUE=false;
 if(argc==2&&std::string(argv[1])=="--nnue-embedded-selftest"){std::cout<<(network.loaded?"embedded-nnue-ok":"embedded-nnue-missing")<<'\n';return network.loaded?0:1;}
 if(argc==2&&std::string(argv[1])=="--nnue-accumulator-selftest"){const bool ok=nnueAccumulatorSelfTest();std::cout<<(ok?"nnue-accumulator-ok":"nnue-accumulator-failed")<<std::endl;return ok?0:1;}
 if(argc==2&&std::string(argv[1])=="--bitboard-selftest"){const bool ok=PeriBitboards::selfTest();std::cout<<(ok?"ok":"failed")<<'\n';return ok?0:1;}
 if(argc==2&&std::string(argv[1])=="--eval-cache-selftest"){const bool ok=evalCacheSelfTest();std::cout<<(ok?"ok":"failed")<<'\n';return ok?0:1;}
 if(argc==3&&std::string(argv[1])=="--threat-score-fen"){Position p;if(!loadFen(p,argv[2]))return 2;std::cout<<predictedOpponentThreatPenalty(p,-p.side)<<'\n';return 0;}
 if(argc==3&&std::string(argv[1])=="--king-safety-fen"){Position p;if(!loadFen(p,argv[2]))return 2;std::cout<<kingSafetyPenalty(p,p.side)<<'\n';return 0;}
 if(argc==3&&std::string(argv[1])=="--book-key-fen"){Position p;if(!loadFen(p,argv[2]))return 2;std::cout<<std::hex<<hash(p)<<'\n';return 0;}
 if((argc==3&&std::string(argv[1])=="--perft")||(argc==4&&std::string(argv[1])=="--perft-fen")){Position p;bool ok=argc==3?loadFen(p,START_FEN):loadFen(p,argv[3]);if(!ok)return 2;std::function<uint64_t(const Position&,int)>perft=[&](const Position&x,int d)->uint64_t{if(!d)return 1;uint64_t n=0;for(auto&m:legal(x))n+=perft(play(x,m),d-1);return n;};std::cout<<perft(p,std::max(0,std::atoi(argv[2])))<<'\n';return 0;}
 if(argc==4&&std::string(argv[1])=="--nnue-eval"){Position p;if(!loadFen(p,argv[3]))return 2;if(!network.load(argv[2]))return 3;std::cout<<network.eval(p)<<'\n';return 0;}
 if(argc==3&&std::string(argv[1])=="--moves-fen"){Position p;if(!loadFen(p,argv[2]))return 2;for(const auto&m:legal(p))std::cout<<uciMove(m)<<'\n';return 0;}
 const int defaultThreads=std::clamp((int)std::thread::hardware_concurrency(),1,4);Position pos;loadFen(pos,START_FEN);size_t hashMB=32;int threadCount=defaultThreads;bool specialistsEnabled=true;std::string nnuePath;std::string line;gameHistory.clear();gameHistory.push_back(hash(pos));
 while(std::getline(std::cin,line)){std::istringstream in(line);std::string cmd;in>>cmd;
 if(cmd=="uci"){std::cout<<"id name PeriChess 5.2.2\nid author alasdeperiquito-sketch\noption name Hash type spin default 32 min 1 max 2048\noption name Threads type spin default "<<defaultThreads<<" min 1 max 4\noption name Specialists type check default true\noption name ThreatAnalysis type check default true\noption name UseNNUE type check default false\noption name EvalFile type string default <empty>\noption name OwnBook type check default false\noption name BookFile type string default <empty>\noption name Clear Hash type button\nuciok"<<std::endl;}
 else if(cmd=="isready")std::cout<<"readyok"<<std::endl;
 else if(cmd=="setoption"){stopAndJoin();std::string a,b,name,value;in>>a;if(a=="name"){while(in>>b&&b!="value"){if(!name.empty())name+=' ';name+=b;}if(b=="value")std::getline(in,value);while(!value.empty()&&value.front()==' ')value.erase(value.begin());if(name=="Hash"){try{hashMB=std::clamp<size_t>(std::stoul(value),1,2048);}catch(...){}}else if(name=="Threads"){try{threadCount=std::clamp(std::stoi(value),1,4);}catch(...){}}else if(name=="Specialists")specialistsEnabled=(value=="true"||value=="1");else if(name=="ThreatAnalysis")threatAnalysis=(value=="true"||value=="1");else if(name=="UseNNUE")useNNUE=(value=="true"||value=="1");else if(name=="OwnBook")ownBook=(value=="true"||value=="1");else if(name=="BookFile"){if(!value.empty()&&!loadOpeningBook(value))std::cerr<<"info string opening book unavailable or empty"<<std::endl;}else if(name=="Clear Hash"){std::fill(globalTT.begin(),globalTT.end(),TTEntry{});}else if(name=="EvalFile"){nnuePath=value;if(!nnuePath.empty()){if(!network.load(nnuePath))std::cerr<<"info string NNUE load failed; classical evaluation remains available"<<std::endl;else std::cerr<<"info string NNUE loaded"<<std::endl;}}}}
 else if(cmd=="ucinewgame"){stopAndJoin();std::fill(globalTT.begin(),globalTT.end(),TTEntry{});loadFen(pos,START_FEN);gameHistory.clear();gameHistory.push_back(hash(pos));}
 else if(cmd=="position"){stopAndJoin();std::string kind;in>>kind;Position cand;bool ok=false;if(kind=="startpos")ok=loadFen(cand,START_FEN);else if(kind=="fen"){std::string fen,part;for(int i=0;i<6&&in>>part;++i){if(i)fen+=' ';fen+=part;}ok=loadFen(cand,fen);}if(ok){std::vector<uint64_t> history;history.push_back(hash(cand));std::string tok;if(in>>tok&&tok=="moves")while(in>>tok){if(!applyUciMove(cand,tok)){ok=false;break;}history.push_back(hash(cand));}if(ok){pos=cand;gameHistory=std::move(history);}}}
 else if(cmd=="go"){stopAndJoin();stopSearch.store(false);if(ownBook){Move bm=findBookMove(pos);if(bm.from>=0){std::cout<<"bestmove "<<uciMove(bm)<<std::endl;continue;}}int depth=64,mt=0,wt=-1,bt=-1,wi=0,bi=0,mtg=0;uint64_t nodeLimit=0;bool infinite=false;std::string t;while(in>>t){if(t=="depth")in>>depth;else if(t=="movetime")in>>mt;else if(t=="wtime")in>>wt;else if(t=="btime")in>>bt;else if(t=="winc")in>>wi;else if(t=="binc")in>>bi;else if(t=="movestogo")in>>mtg;else if(t=="infinite")infinite=true;else if(t=="nodes")in>>nodeLimit;}
  Position snapshot=pos;auto prior=gameHistory;const int workers=threadCount;const bool useSpecialists=specialistsEnabled;const bool threatAnalysisEnabled=threatAnalysis;const uint8_t generation=++currentGeneration;worker=std::thread([snapshot,depth,mt,wt,bt,wi,bi,mtg,infinite,hashMB,nodeLimit,prior,workers,generation,useSpecialists,threatAnalysisEnabled](){
   const int maxDepth=std::clamp(depth,1,MAX_PLY-2);
   // Every search worker shares one hash table; initialize it before launching threads.
   const size_t workerHashMB=hashMB;
   const uint64_t perWorkerNodes=nodeLimit;
   const size_t ttEntries=std::max<size_t>(4,(hashMB*1024*1024/sizeof(TTEntry)/4)*4);
   if(globalTT.size()!=ttEntries)globalTT.assign(ttEntries,TTEntry{});
   std::vector<std::thread> helpers;helpers.reserve((size_t)workers-1);std::atomic<uint32_t> sharedRootHint{0};std::atomic<uint64_t> sharedNodes{0};
   for(int i=1;i<workers;++i){helpers.emplace_back([&,i](){
    auto seeds=legal(snapshot);
    std::vector<TTEntry> unused;
    Searcher helper(workerHashMB,globalTT,stopSearch,perWorkerNodes,prior,generation,&sharedRootHint,&sharedNodes);
    helper.started=std::chrono::steady_clock::now();
    if(seeds.empty())return;
    if(!useSpecialists||i==1||!threatAnalysisEnabled){
     // Lazy-SMP helper: same root and shared TT, with a distinct root ordering hint.
     std::stable_sort(seeds.begin(),seeds.end(),[&](const Move&a,const Move&b){return helper.scoreMove(snapshot,a,{},0)>helper.scoreMove(snapshot,b,{},0);});
     const Move seed=seeds[(size_t)i%seeds.size()];
     (void)helper.run(snapshot,maxDepth,mt,wt,bt,wi,bi,mtg,infinite,false,seed,false,false);
     return;
    }
    // CPU 3: bounded tactical shortlist, no duplicate alpha-beta tree.
    auto quickScore=[&](const Move&m){
     int score=0;char victim=snapshot.b[m.to];if(m.ep)victim=snapshot.side==1?'p':'P';
     if(victim)score+=basePieceValue(victim)*16-basePieceValue(snapshot.b[m.from]);
     if(m.promotion)score+=basePieceValue(m.promotion)*8;
     const Position child=play(snapshot,m);if(check(child,-snapshot.side))score+=500;
     return score;
    };
    std::stable_sort(seeds.begin(),seeds.end(),[&](const Move&a,const Move&b){return quickScore(a)>quickScore(b);});
    const size_t shortlist=std::min<size_t>(4,seeds.size());
    int bestScore=-INF;Move safest{};
    for(size_t n=0;n<shortlist;++n){
     if(stopSearch.load(std::memory_order_relaxed))return;
     const Move& candidate=seeds[n];const Position child=play(snapshot,candidate);
     int score=threatAnalysisEnabled?-predictedOpponentThreatPenalty(child,snapshot.side):0;
     if(snapshot.b[candidate.to]||candidate.ep)score+=staticExchange(snapshot,candidate);
     if(check(child,-snapshot.side))score+=35;
     if(i==3){
      // CPU 4 probes only forced opponent replies for the same tiny root shortlist.
      int forcing=0;auto replies=legal(child);
      for(const Move& reply:replies){
       if(stopSearch.load(std::memory_order_relaxed))return;
       const Position after=play(child,reply);
       if(check(after,snapshot.side)&&legal(after).empty()){forcing+=100000;break;}
       if(child.b[reply.to]||reply.ep)forcing+=std::max(0,staticExchange(child,reply));
      }
      score-=forcing;
     }
     if(score>bestScore){bestScore=score;safest=candidate;}
    }
    if(safest.from>=0){uint32_t raw=0x80000000u|(uint32_t)safest.from|((uint32_t)safest.to<<7)|((uint32_t)(unsigned char)safest.promotion<<14);sharedRootHint.store(raw,std::memory_order_relaxed);}
   });}
   Searcher primary(workerHashMB,globalTT,stopSearch,perWorkerNodes,prior,generation,&sharedRootHint,&sharedNodes);primary.started=std::chrono::steady_clock::now();Move m=primary.run(snapshot,maxDepth,mt,wt,bt,wi,bi,mtg,infinite,true);
   stopSearch.store(true);for(auto&h:helpers)if(h.joinable())h.join();
   std::lock_guard<std::mutex>g(outputMutex);std::cout<<"bestmove "<<(m.from<0?"0000":uciMove(m))<<std::endl;
  });}
 else if(cmd=="stop")stopAndJoin();
 else if(cmd=="quit"){stopAndJoin();break;}
 }
 stopAndJoin();return 0;
}