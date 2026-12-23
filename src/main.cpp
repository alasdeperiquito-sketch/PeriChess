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
#include <vector>

namespace {
constexpr int INF=32000, MATE=30000, MAX_PLY=128;
constexpr const char* START_FEN="rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
struct Move { int from=-1,to=-1; char promotion=0; bool ep=false,castle=false; };
struct Position { std::array<char,128> b{}; int side=1,castle=15,ep=-1,half=0,full=1; };
int color(char p){return !p?0:(std::isupper((unsigned char)p)?1:-1);}
char lower(char p){return (char)std::tolower((unsigned char)p);}
bool valid(int s){return s>=0&&s<128&&!(s&0x88);}
int fileOf(int s){return s&7;} int rankOf(int s){return s>>4;}
std::string sqName(int s){std::string x="a1";x[0]=char('a'+fileOf(s));x[1]=char('1'+rankOf(s));return x;}
int parseSq(const std::string&s){if(s.size()!=2||s[0]<'a'||s[0]>'h'||s[1]<'1'||s[1]>'8')return -1;return(s[1]-'1')*16+s[0]-'a';}
bool loadFen(Position&p,const std::string&fen){
 p=Position{};p.castle=0;std::istringstream in(fen);std::string place,stm,rights,ep;
 if(!(in>>place>>stm>>rights>>ep))return false;int r=7,f=0;
 for(char c:place){if(c=='/'){if(f!=8||r==0)return false;--r;f=0;}else if(c>='1'&&c<='8'){f+=c-'0';if(f>8)return false;}else if(std::string("pnbrqkPNBRQK").find(c)!=std::string::npos){if(f>=8)return false;p.b[r*16+f++]=c;}else return false;}
 if(r!=0||f!=8)return false;if(stm=="w")p.side=1;else if(stm=="b")p.side=-1;else return false;
 if(rights!="-")for(char c:rights){if(c=='K')p.castle|=1;else if(c=='Q')p.castle|=2;else if(c=='k')p.castle|=4;else if(c=='q')p.castle|=8;else return false;}
 if(ep!="-"){p.ep=parseSq(ep);if(p.ep<0)return false;}in>>p.half>>p.full;
 int wk=0,bk=0;for(int s=0;s<128;++s)if(valid(s)){wk+=p.b[s]=='K';bk+=p.b[s]=='k';}return wk==1&&bk==1;
}
int kingSq(const Position&p,int side){for(int s=0;s<128;++s)if(valid(s)&&p.b[s]==(side==1?'K':'k'))return s;return -1;}
bool attacked(const Position&p,int t,int by){
 int pd=by*16;for(int df:{-1,1}){int s=t-pd-df;if(valid(s)&&p.b[s]==(by==1?'P':'p'))return true;}
 for(int d:{33,31,18,14,-14,-18,-31,-33}){int s=t+d;if(valid(s)&&p.b[s]==(by==1?'N':'n'))return true;}
 for(int d:{1,-1,16,-16,15,17,-15,-17}){int s=t+d;if(valid(s)&&p.b[s]==(by==1?'K':'k'))return true;}
 for(int d:{1,-1,16,-16,15,17,-15,-17}){int s=t+d,dist=1;while(valid(s)){char q=p.b[s];if(q){if(color(q)==by){char z=lower(q);if(z=='q'||(dist==1&&z=='k')||((d==1||d==-1||d==16||d==-16)&&z=='r')||((d==15||d==17||d==-15||d==-17)&&z=='b'))return true;}break;}s+=d;++dist;}}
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
 n.half=(lower(pc)=='p'||cap||m.ep)?0:p.half+1;if(p.side==-1)++n.full;n.side=-p.side;return n;
}
void pawnAdd(std::vector<Move>&v,int a,int b,bool ep=false){if(rankOf(b)==0||rankOf(b)==7)for(char c:std::string("qrbn"))v.push_back({a,b,c,ep,false});else v.push_back({a,b,0,ep,false});}
std::vector<Move> pseudo(const Position&p){
 std::vector<Move>v;for(int a=0;a<128;++a){if(!valid(a)){a+=7;continue;}char pc=p.b[a];if(!pc||color(pc)!=p.side)continue;char t=lower(pc);
 if(t=='p'){int d=p.side*16,b=a+d;if(valid(b)&&!p.b[b]){pawnAdd(v,a,b);int c=a+2*d;if(rankOf(a)==(p.side==1?1:6)&&!p.b[c])v.push_back({a,c});}for(int df:{-1,1}){int c=a+d+df;if(valid(c)&&((p.b[c]&&color(p.b[c])==-p.side)||c==p.ep)){if(c==p.ep)pawnAdd(v,a,c,true);else pawnAdd(v,a,c);}}continue;}
 if(t=='n'){for(int d:{33,31,18,14,-14,-18,-31,-33}){int b=a+d;if(valid(b)&&color(p.b[b])!=p.side)v.push_back({a,b});}continue;}
 for(int d:{1,-1,16,-16,15,17,-15,-17}){bool diag=(d==15||d==17||d==-15||d==-17);if((t=='b'&&!diag)||(t=='r'&&diag))continue;int b=a+d;while(valid(b)){if(color(p.b[b])==p.side)break;if(lower(p.b[b])!='k')v.push_back({a,b});if(p.b[b]||t=='k')break;b+=d;}}
 if(t=='k'&&a==(p.side==1?4:116)&&!check(p,p.side)){int ks=p.side==1?1:4,qs=p.side==1?2:8;char rook=p.side==1?'R':'r';if((p.castle&ks)&&p.b[a+3]==rook&&!p.b[a+1]&&!p.b[a+2]&&!attacked(p,a+1,-p.side)&&!attacked(p,a+2,-p.side))v.push_back({a,a+2,0,false,true});if((p.castle&qs)&&p.b[a-4]==rook&&!p.b[a-1]&&!p.b[a-2]&&!p.b[a-3]&&!attacked(p,a-1,-p.side)&&!attacked(p,a-2,-p.side))v.push_back({a,a-2,0,false,true});}
 }return v;
}
std::vector<Move> legal(const Position&p){std::vector<Move>v;for(auto&m:pseudo(p)){auto n=play(p,m);if(!check(n,p.side))v.push_back(m);}return v;}
std::string uciMove(const Move&m){std::string s=sqName(m.from)+sqName(m.to);if(m.promotion)s+=m.promotion;return s;}
bool applyUciMove(Position&p,const std::string&s){for(auto&m:legal(p))if(uciMove(m)==s){p=play(p,m);return true;}return false;}
int value(char p){switch(lower(p)){case'p':return 100;case'n':return 320;case'b':return 335;case'r':return 500;case'q':return 900;default:return 0;}}
uint64_t splitmix(uint64_t&x){uint64_t z=(x+=0x9e3779b97f4a7c15ULL);z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;z=(z^(z>>27))*0x94d049bb133111ebULL;return z^(z>>31);}
struct Zobrist{uint64_t piece[12][128]{},side=0,castle[16]{},ep[128]{};Zobrist(){uint64_t s=0x5045524943484553ULL;for(auto&r:piece)for(auto&x:r)x=splitmix(s);side=splitmix(s);for(auto&x:castle)x=splitmix(s);for(auto&x:ep)x=splitmix(s);}};
Zobrist Z;
int pieceIndex(char p){std::string x="PNBRQKpnbrqk";auto q=x.find(p);return q==std::string::npos?0:(int)q;}
uint64_t hash(const Position&p){uint64_t h=Z.castle[p.castle];for(int s=0;s<128;++s)if(valid(s)&&p.b[s])h^=Z.piece[pieceIndex(p.b[s])][s];if(p.side==-1)h^=Z.side;if(p.ep>=0)h^=Z.ep[p.ep];return h;}
std::vector<uint64_t> gameHistory;
struct NNUE{
 bool loaded=false;std::array<float,768*64> emb{};std::array<float,32*64> hw{};std::array<float,32> hb{};std::array<float,32> ow{};float ob=0;
 bool load(const std::string&path){loaded=false;std::ifstream f(path,std::ios::binary);if(!f)return false;char magic[8];uint32_t h[4]{};f.read(magic,8);f.read((char*)h,16);if(!f||std::memcmp(magic,"PCNNUE01",8)||h[0]!=1||h[1]!=768||h[2]!=64||h[3]!=32)return false;
 f.read((char*)emb.data(),sizeof(emb));f.read((char*)hw.data(),sizeof(hw));f.read((char*)hb.data(),sizeof(hb));f.read((char*)ow.data(),sizeof(ow));f.read((char*)&ob,sizeof(ob));if(!f)return false;char extra;if(f.read(&extra,1))return false;auto finite=[](const auto& values){return std::all_of(values.begin(),values.end(),[](float x){return std::isfinite(x);});};if(!finite(emb)||!finite(hw)||!finite(hb)||!finite(ow)||!std::isfinite(ob))return false;loaded=true;return true;}
 int eval(const Position&p)const{float a[64]{};for(int s=0;s<128;++s)if(valid(s)&&p.b[s]){int pi=pieceIndex(p.b[s]);int rel=(p.side==1?pi:(pi<6?pi+6:pi-6));int sq=p.side==1?(rankOf(s)*8+fileOf(s)):((7-rankOf(s))*8+fileOf(s));const float*r=&emb[(rel*64+sq)*64];for(int j=0;j<64;++j)a[j]+=r[j];}
 float h[32];for(int i=0;i<32;++i){float z=hb[i];for(int j=0;j<64;++j)z+=hw[i*64+j]*a[j];h[i]=std::max(0.0f,z);}float out=ob;for(int i=0;i<32;++i)out+=ow[i]*h[i];return (int)std::lround(std::tanh(out)*1000.0f);}
};
NNUE network;bool useNNUE=false;
int evaluate(const Position&p){if(useNNUE&&network.loaded)return network.eval(p);int score=0;for(int s=0;s<128;++s)if(valid(s)&&p.b[s]){char pc=p.b[s];int sign=color(pc),v=value(pc);int center=6-(std::abs(2*fileOf(s)-7)+std::abs(2*rankOf(s)-7))/2;if(lower(pc)=='p')v+=(sign==1?rankOf(s):7-rankOf(s))*5;if(lower(pc)=='n'||lower(pc)=='b')v+=center*4;score+=sign*v;}return p.side*score;}
struct TTEntry{uint64_t key=0;Move best{};int score=0,depth=-1,bound=0;};
std::mutex outputMutex;
struct Searcher{
 std::vector<TTEntry>tt;std::array<std::array<Move,2>,MAX_PLY>killers{};int history[2][128][128]{};std::atomic<bool>&stop;std::chrono::steady_clock::time_point deadline{};bool timed=false;uint64_t nodes=0,nodeLimit=0;Move rootBest{};std::vector<uint64_t> repetition;
 explicit Searcher(size_t mb,std::atomic<bool>&s,uint64_t limit,const std::vector<uint64_t>& prior):tt(std::max<size_t>(1,mb*1024*1024/sizeof(TTEntry))),stop(s),nodeLimit(limit),repetition(prior){}
 bool stopped(){if(stop.load())return true;if(nodeLimit&&nodes>=nodeLimit){stop.store(true);return true;}if(timed&&((nodes&2047)==0)&&std::chrono::steady_clock::now()>=deadline){stop.store(true);return true;}return false;}
 bool repeated(uint64_t k)const{return std::count(repetition.begin(),repetition.end(),k)>=2;}
 int scoreMove(const Position&p,const Move&m,const Move&ttm,int ply){if(m.from==ttm.from&&m.to==ttm.to&&m.promotion==ttm.promotion)return 2000000;if(m.promotion)return 1000000+value(m.promotion);char c=p.b[m.to];if(m.ep)c=p.side==1?'p':'P';if(c)return 1000000+value(c)*10-value(p.b[m.from]);if(ply<MAX_PLY){for(int k=0;k<2;++k)if(killers[ply][k].from==m.from&&killers[ply][k].to==m.to)return 900000-k;}return history[p.side==1?0:1][m.from][m.to];}
 int qsearch(const Position&p,int alpha,int beta,int ply){if(ply>=MAX_PLY-1)return evaluate(p);if(stopped())return 0;++nodes;uint64_t key=hash(p);if(repeated(key))return 0;repetition.push_back(key);struct PopQ{std::vector<uint64_t>&v;~PopQ(){v.pop_back();}} pop{repetition};bool chk=check(p,p.side);int stand=chk?-INF:evaluate(p);if(!chk){if(stand>=beta)return beta;if(stand>alpha)alpha=stand;}auto ms=legal(p);if(ms.empty())return chk?-MATE+ply:0;if(!chk)ms.erase(std::remove_if(ms.begin(),ms.end(),[&](const Move&m){return !m.ep&&!m.promotion&&!p.b[m.to];}),ms.end());std::stable_sort(ms.begin(),ms.end(),[&](const Move&a,const Move&b){return scoreMove(p,a,{},ply)>scoreMove(p,b,{},ply);});for(auto&m:ms){int sc=-qsearch(play(p,m),-beta,-alpha,ply+1);if(sc>=beta)return beta;if(sc>alpha)alpha=sc;}return alpha;}
 int search(const Position&p,int depth,int alpha,int beta,int ply){if(stopped())return 0;++nodes;if(p.half>=100)return 0;if(ply>=MAX_PLY-1)return evaluate(p);if(depth<=0)return qsearch(p,alpha,beta,ply);uint64_t repKey=hash(p);if(repeated(repKey))return 0;repetition.push_back(repKey);struct PopS{std::vector<uint64_t>&v;~PopS(){v.pop_back();}} pop{repetition};uint64_t key=repKey^((uint64_t)std::min(p.half,100)*0x9e3779b97f4a7c15ULL);bool chk=check(p,p.side);if(chk)++depth;TTEntry&e=tt[key%tt.size()];Move ttMove{};if(e.key==key){ttMove=e.best;int v=e.score;if(v>MATE-1000)v-=ply;else if(v< -MATE+1000)v+=ply;if(e.depth>=depth){if(e.bound==0)return v;if(e.bound==1&&v<=alpha)return v;if(e.bound==2&&v>=beta)return v;}}
 int orig=alpha;auto ms=legal(p);if(ms.empty())return chk?-MATE+ply:0;std::stable_sort(ms.begin(),ms.end(),[&](const Move&a,const Move&b){return scoreMove(p,a,ttMove,ply)>scoreMove(p,b,ttMove,ply);});int best=-INF;Move bestMove=ms[0];bool first=true;for(auto&m:ms){int sc;if(first){sc=-search(play(p,m),depth-1,-beta,-alpha,ply+1);first=false;}else{sc=-search(play(p,m),depth-1,-alpha-1,-alpha,ply+1);if(!stopped()&&sc>alpha&&sc<beta)sc=-search(play(p,m),depth-1,-beta,-alpha,ply+1);}if(stopped())return 0;if(sc>best){best=sc;bestMove=m;}if(sc>alpha)alpha=sc;if(alpha>=beta){if(!p.b[m.to]&&!m.ep&&!m.promotion&&ply<MAX_PLY){killers[ply][1]=killers[ply][0];killers[ply][0]=m;history[p.side==1?0:1][m.from][m.to]+=depth*depth;}break;}}
 e={key,bestMove,best,depth,(best<=orig?1:(best>=beta?2:0))};if(best>MATE-1000)e.score+=ply;else if(best< -MATE+1000)e.score-=ply;return best;
 }
 Move run(const Position&p,int maxDepth,int moveTime,int wtime,int btime,int winc,int binc,int movestogo,bool infinite){
  auto root=legal(p);if(root.empty())return{};rootBest=root[0];uint64_t rootKey=hash(p);if(!repetition.empty()&&repetition.back()==rootKey)repetition.pop_back();repetition.push_back(rootKey);timed=false;
  if(moveTime>0){timed=true;deadline=std::chrono::steady_clock::now()+std::chrono::milliseconds(moveTime);}
  else if(!infinite&&(wtime>=0||btime>=0)){int t=p.side==1?wtime:btime,inc=p.side==1?winc:binc;if(t>=0){int budget=std::max(10,t/(movestogo>0?movestogo:30)+inc*3/4);budget=std::min(budget,std::max(10,t/3));timed=true;deadline=std::chrono::steady_clock::now()+std::chrono::milliseconds(budget);}}
  for(int d=1;d<=maxDepth&&!stopped();++d){int alpha=-INF,beta=INF;Move candidate=rootBest;for(auto&m:root){int sc=-search(play(p,m),d-1,-beta,-alpha,1);if(stopped())break;if(sc>alpha){alpha=sc;candidate=m;}}if(!stopped()){rootBest=candidate;auto ms=std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();(void)ms;{std::lock_guard<std::mutex>g(outputMutex);std::cout<<"info depth "<<d<<" score cp "<<alpha<<" nodes "<<nodes<<" time "<<std::max<long long>(1,std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now()-started).count())<<" pv "<<uciMove(rootBest)<<std::endl;}}}
  return rootBest;
 }
 std::chrono::steady_clock::time_point started;
};
std::atomic<bool> stopSearch{false};std::thread worker;
void stopAndJoin(){if(worker.joinable()){stopSearch.store(true);worker.join();}}
}
int main(int argc,char**argv){
 if((argc==3&&std::string(argv[1])=="--perft")||(argc==4&&std::string(argv[1])=="--perft-fen")){Position p;bool ok=argc==3?loadFen(p,START_FEN):loadFen(p,argv[3]);if(!ok)return 2;std::function<uint64_t(const Position&,int)>perft=[&](const Position&x,int d)->uint64_t{if(!d)return 1;uint64_t n=0;for(auto&m:legal(x))n+=perft(play(x,m),d-1);return n;};std::cout<<perft(p,std::max(0,std::atoi(argv[2])))<<'\n';return 0;}
 if(argc==4&&std::string(argv[1])=="--nnue-eval"){Position p;if(!loadFen(p,argv[3]))return 2;if(!network.load(argv[2]))return 3;std::cout<<network.eval(p)<<'\n';return 0;}
 if(argc==3&&std::string(argv[1])=="--moves-fen"){Position p;if(!loadFen(p,argv[2]))return 2;for(const auto&m:legal(p))std::cout<<uciMove(m)<<'\n';return 0;}
 Position pos;loadFen(pos,START_FEN);size_t hashMB=32;std::string nnuePath;std::string line;gameHistory.clear();gameHistory.push_back(hash(pos));
 while(std::getline(std::cin,line)){std::istringstream in(line);std::string cmd;in>>cmd;
 if(cmd=="uci"){std::cout<<"id name PeriChess 1.0.0\nid author alasdeperiquito-sketch\noption name Hash type spin default 32 min 1 max 2048\noption name UseNNUE type check default false\noption name EvalFile type string default <empty>\nuciok"<<std::endl;}
 else if(cmd=="isready")std::cout<<"readyok"<<std::endl;
 else if(cmd=="setoption"){stopAndJoin();std::string a,b,name,value;in>>a;if(a=="name"){while(in>>b&&b!="value"){if(!name.empty())name+=' ';name+=b;}if(b=="value")std::getline(in,value);while(!value.empty()&&value.front()==' ')value.erase(value.begin());if(name=="Hash"){try{hashMB=std::clamp<size_t>(std::stoul(value),1,2048);}catch(...){}}else if(name=="UseNNUE")useNNUE=(value=="true"||value=="1");else if(name=="EvalFile"){nnuePath=value;if(!nnuePath.empty()){if(!network.load(nnuePath))std::cerr<<"info string NNUE load failed; classical evaluation remains available"<<std::endl;else std::cerr<<"info string NNUE loaded"<<std::endl;}}}}
 else if(cmd=="ucinewgame"){stopAndJoin();loadFen(pos,START_FEN);gameHistory.clear();gameHistory.push_back(hash(pos));}
 else if(cmd=="position"){stopAndJoin();std::string kind;in>>kind;Position cand;bool ok=false;if(kind=="startpos")ok=loadFen(cand,START_FEN);else if(kind=="fen"){std::string fen,part;for(int i=0;i<6&&in>>part;++i){if(i)fen+=' ';fen+=part;}ok=loadFen(cand,fen);}if(ok){std::vector<uint64_t> history;history.push_back(hash(cand));std::string tok;if(in>>tok&&tok=="moves")while(in>>tok){if(!applyUciMove(cand,tok)){ok=false;break;}history.push_back(hash(cand));}if(ok){pos=cand;gameHistory=std::move(history);}}}
 else if(cmd=="go"){stopAndJoin();stopSearch.store(false);int depth=64,mt=0,wt=-1,bt=-1,wi=0,bi=0,mtg=0;uint64_t nodeLimit=0;bool infinite=false;std::string t;while(in>>t){if(t=="depth")in>>depth;else if(t=="movetime")in>>mt;else if(t=="wtime")in>>wt;else if(t=="btime")in>>bt;else if(t=="winc")in>>wi;else if(t=="binc")in>>bi;else if(t=="movestogo")in>>mtg;else if(t=="infinite")infinite=true;else if(t=="nodes")in>>nodeLimit;}
  Position snapshot=pos;auto prior=gameHistory;worker=std::thread([snapshot,depth,mt,wt,bt,wi,bi,mtg,infinite,hashMB,nodeLimit,prior](){Searcher s(hashMB,stopSearch,nodeLimit,prior);s.started=std::chrono::steady_clock::now();Move m=s.run(snapshot,std::clamp(depth,1,MAX_PLY-2),mt,wt,bt,wi,bi,mtg,infinite);std::lock_guard<std::mutex>g(outputMutex);std::cout<<"bestmove "<<(m.from<0?"0000":uciMove(m))<<std::endl;});}
 else if(cmd=="stop")stopAndJoin();
 else if(cmd=="quit"){stopAndJoin();break;}
 }
 stopAndJoin();return 0;
}