#include <algorithm>
#include <array>
#include <cctype>
#include <cstdlib>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

namespace {
constexpr int INF = 32000, MATE = 30000;
constexpr const char* START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
struct Move { int from=-1, to=-1; char promotion=0; bool ep=false, castle=false; };
struct Position {
    std::array<char,128> board{};
    int side=1, castle=15, ep=-1, halfmove=0, fullmove=1;
};
int color(char p) { return !p ? 0 : (std::isupper(static_cast<unsigned char>(p)) ? 1 : -1); }
char lower(char p) { return static_cast<char>(std::tolower(static_cast<unsigned char>(p))); }
bool valid(int s) { return s>=0 && s<128 && !(s&0x88); }
int fileOf(int s) { return s&7; }
int rankOf(int s) { return s>>4; }
std::string squareName(int s) { std::string x="a1"; x[0]=char('a'+fileOf(s)); x[1]=char('1'+rankOf(s)); return x; }
int parseSquare(const std::string& s) { if(s.size()!=2||s[0]<'a'||s[0]>'h'||s[1]<'1'||s[1]>'8') return -1; return (s[1]-'1')*16+s[0]-'a'; }
bool loadFen(Position& p, const std::string& fen) {
    p.board.fill(0); p.side=1; p.castle=0; p.ep=-1; p.halfmove=0; p.fullmove=1;
    std::istringstream in(fen); std::string placement, stm, rights, ep;
    if(!(in>>placement>>stm>>rights>>ep)) return false;
    int rank=7,file=0;
    for(char c:placement) {
        if(c=='/') { if(file!=8||rank==0) return false; --rank; file=0; }
        else if(c>='1'&&c<='8') { file+=c-'0'; if(file>8) return false; }
        else if(std::string("pnbrqkPNBRQK").find(c)!=std::string::npos) { if(file>=8) return false; p.board[rank*16+file++]=c; }
        else return false;
    }
    if(rank!=0||file!=8) return false;
    if(stm=="w") p.side=1; else if(stm=="b") p.side=-1; else return false;
    if(rights!="-") for(char c:rights) { if(c=='K')p.castle|=1;else if(c=='Q')p.castle|=2;else if(c=='k')p.castle|=4;else if(c=='q')p.castle|=8;else return false; }
    if(ep!="-") { p.ep=parseSquare(ep); if(p.ep<0) return false; }
    in>>p.halfmove>>p.fullmove;
    int wk=0,bk=0; for(int s=0;s<128;++s) if(valid(s)) { wk+=p.board[s]=='K'; bk+=p.board[s]=='k'; }
    return wk==1&&bk==1;
}
int kingSquare(const Position& p,int side) { for(int s=0;s<128;++s) if(valid(s)&&p.board[s]==(side==1?'K':'k')) return s; return -1; }
bool attacked(const Position& p,int target,int by) {
    const int pawnDir=by==1?16:-16;
    for(int df:{-1,1}) { int from=target-pawnDir-df; if(valid(from)&&p.board[from]==(by==1?'P':'p')) return true; }
    static constexpr int knight[]={33,31,18,14,-14,-18,-31,-33};
    for(int d:knight) { int s=target+d; if(valid(s)&&p.board[s]==(by==1?'N':'n')) return true; }
    static constexpr int king[]={1,-1,16,-16,15,17,-15,-17};
    for(int d:king) { int s=target+d; if(valid(s)&&p.board[s]==(by==1?'K':'k')) return true; }
    for(int d:{1,-1,16,-16,15,17,-15,-17}) {
        int s=target+d, distance=1;
        while(valid(s)) { char q=p.board[s]; if(q) { if(color(q)==by) { char t=lower(q); if(t=='q'||(distance==1&&t=='k')||((d==1||d==-1||d==16||d==-16)&&t=='r')||((d==15||d==17||d==-15||d==-17)&&t=='b')) return true; } break; } s+=d; ++distance; }
    }
    return false;
}
bool inCheck(const Position& p,int side) { int k=kingSquare(p,side); return k<0||attacked(p,k,-side); }
Position makeMove(const Position& p,const Move& m) {
    Position n=p; char piece=n.board[m.from], captured=n.board[m.to]; n.board[m.from]=0; n.board[m.to]=m.promotion?(p.side==1?char(std::toupper(m.promotion)):m.promotion):piece;
    if(m.ep) n.board[m.to-(p.side*16)]=0;
    if(m.castle) { if(m.to>m.from) { n.board[m.from+1]=n.board[m.from+3]; n.board[m.from+3]=0; } else { n.board[m.from-1]=n.board[m.from-4]; n.board[m.from-4]=0; } }
    if(piece=='K') n.castle&=~3;
    if(piece=='k') n.castle&=~12;
    if(m.from==0||m.to==0)n.castle&=~8;
    if(m.from==7||m.to==7)n.castle&=~4;
    if(m.from==112||m.to==112)n.castle&=~2;
    if(m.from==119||m.to==119)n.castle&=~1;
    n.ep=-1; if(lower(piece)=='p'&&std::abs(m.to-m.from)==32)n.ep=(m.to+m.from)/2;
    n.halfmove=(lower(piece)=='p'||captured||m.ep)?0:p.halfmove+1; if(p.side==-1)++n.fullmove; n.side=-p.side; return n;
}
void addPawnMove(std::vector<Move>& out,int from,int to,bool ep=false) {
    if(rankOf(to)==0||rankOf(to)==7) for(char q:std::string("qrbn")) out.push_back({from,to,q,ep,false}); else out.push_back({from,to,0,ep,false});
}
std::vector<Move> pseudoMoves(const Position& p) {
    std::vector<Move> out;
    static constexpr int knight[]={33,31,18,14,-14,-18,-31,-33};
    for(int from=0;from<128;++from) { if(!valid(from)) { from+=7; continue; } char piece=p.board[from]; if(!piece||color(piece)!=p.side) continue; char t=lower(piece);
        if(t=='p') { int step=p.side*16, one=from+step; if(valid(one)&&!p.board[one]) { addPawnMove(out,from,one); int two=from+2*step; if(rankOf(from)==(p.side==1?1:6)&&!p.board[two]) out.push_back({from,two}); }
            for(int df:{-1,1}) { int to=from+step+df; if(!valid(to))continue; if(p.board[to]&&color(p.board[to])==-p.side) addPawnMove(out,from,to); else if(to==p.ep) addPawnMove(out,from,to,true); } continue; }
        if(t=='n') { for(int d:knight) { int to=from+d; if(valid(to)&&color(p.board[to])!=p.side)out.push_back({from,to}); } continue; }
        int dirs[8]={1,-1,16,-16,15,17,-15,-17};
        for(int d:dirs) { bool diagonal=(d==15||d==17||d==-15||d==-17); if((t=='b'&&!diagonal)||(t=='r'&&diagonal))continue; int to=from+d; while(valid(to)) { if(color(p.board[to])==p.side)break; if(lower(p.board[to])!='k')out.push_back({from,to}); if(p.board[to]||t=='k')break; to+=d; } }
        if(t=='k'&&from==(p.side==1?4:116)&&!inCheck(p,p.side)) {
            int ks=p.side==1?1:4, qs=p.side==1?2:8; char rook=p.side==1?'R':'r';
            if((p.castle&ks)&&p.board[from+3]==rook&&!p.board[from+1]&&!p.board[from+2]&&!attacked(p,from+1,-p.side)&&!attacked(p,from+2,-p.side))out.push_back({from,from+2,0,false,true});
            if((p.castle&qs)&&p.board[from-4]==rook&&!p.board[from-1]&&!p.board[from-2]&&!p.board[from-3]&&!attacked(p,from-1,-p.side)&&!attacked(p,from-2,-p.side))out.push_back({from,from-2,0,false,true});
        }
    }
    return out;
}
std::vector<Move> legalMoves(const Position& p) { std::vector<Move> out; for(const Move& m:pseudoMoves(p)) { Position n=makeMove(p,m); if(!inCheck(n,p.side))out.push_back(m); } return out; }
std::string moveUci(const Move& m) { std::string s=squareName(m.from)+squareName(m.to); if(m.promotion)s+=m.promotion; return s; }
bool applyUci(Position& p,const std::string& uci) { for(const Move& m:legalMoves(p)) if(moveUci(m)==uci) { p=makeMove(p,m); return true; } return false; }
int pieceValue(char p) { switch(lower(p)){case 'p':return 100;case 'n':return 320;case 'b':return 330;case 'r':return 500;case 'q':return 900;default:return 0;} }
int evaluate(const Position& p) { int score=0; for(int s=0;s<128;++s)if(valid(s)&&p.board[s]) { char pc=p.board[s]; int sign=color(pc), val=pieceValue(pc); int center=6-(std::abs(2*fileOf(s)-7)+std::abs(2*rankOf(s)-7))/2; if(lower(pc)=='p')val+=(sign==1?rankOf(s):7-rankOf(s))*5; if(lower(pc)=='n'||lower(pc)=='b')val+=center*4; score+=sign*val; } return p.side*score; }
int quiescence(const Position& p,int alpha,int beta,int ply) {
    if(ply>=16) return evaluate(p);
    const bool check=inCheck(p,p.side);
    int stand=check?-INF:evaluate(p);
    if(!check) { if(stand>=beta)return beta; if(stand>alpha)alpha=stand; }
    auto moves=legalMoves(p);
    if(moves.empty()) return check?-MATE+ply:0;
    if(!check) moves.erase(std::remove_if(moves.begin(),moves.end(),[&](const Move& m){
        return !m.ep && !m.promotion && p.board[m.to]==0;
    }),moves.end());
    std::stable_sort(moves.begin(),moves.end(),[&](const Move& x,const Move& y){
        int xv=pieceValue(p.board[x.to])*10-pieceValue(p.board[x.from]);
        int yv=pieceValue(p.board[y.to])*10-pieceValue(p.board[y.from]);
        if(x.ep)xv+=1000; if(y.ep)yv+=1000;
        if(x.promotion)xv+=pieceValue(x.promotion); if(y.promotion)yv+=pieceValue(y.promotion);
        return xv>yv;
    });
    for(const Move& m:moves) {
        int score=-quiescence(makeMove(p,m),-beta,-alpha,ply+1);
        if(score>=beta)return beta;
        if(score>alpha)alpha=score;
    }
    return alpha;
}
int negamax(const Position& p,int depth,int alpha,int beta,int ply) {
    auto moves=legalMoves(p);
    if(moves.empty())return inCheck(p,p.side)?-MATE+ply:0;
    if(depth<=0)return quiescence(p,alpha,beta,ply);
    std::stable_sort(moves.begin(),moves.end(),[&](const Move& x,const Move& y){
        int xv=pieceValue(p.board[x.to])*10-pieceValue(p.board[x.from]);
        int yv=pieceValue(p.board[y.to])*10-pieceValue(p.board[y.from]);
        if(x.ep)xv+=1000; if(y.ep)yv+=1000;
        if(x.promotion)xv+=pieceValue(x.promotion); if(y.promotion)yv+=pieceValue(y.promotion);
        return xv>yv;
    });
    int best=-INF;
    for(const Move& m:moves) {
        int score=-negamax(makeMove(p,m),depth-1,-beta,-alpha,ply+1);
        if(score>best)best=score;
        if(score>alpha)alpha=score;
        if(alpha>=beta)break;
    }
    return best;
}
Move findBest(const Position& p,int depth) {
    auto moves=legalMoves(p);
    if(moves.empty())return {};
    std::stable_sort(moves.begin(),moves.end(),[&](const Move& x,const Move& y){
        int xv=pieceValue(p.board[x.to])*10-pieceValue(p.board[x.from]);
        int yv=pieceValue(p.board[y.to])*10-pieceValue(p.board[y.from]);
        if(x.ep)xv+=1000; if(y.ep)yv+=1000;
        if(x.promotion)xv+=pieceValue(x.promotion); if(y.promotion)yv+=pieceValue(y.promotion);
        return xv>yv;
    });
    Move best=moves.front();
    for(int currentDepth=1;currentDepth<=depth;++currentDepth) {
        int alpha=-INF;
        Move iterationBest=best;
        for(const Move& m:moves) {
            int score=-negamax(makeMove(p,m),currentDepth-1,-INF,-alpha,1);
            if(score>alpha) { alpha=score; iterationBest=m; }
        }
        best=iterationBest;
        std::stable_sort(moves.begin(),moves.end(),[&](const Move& x,const Move& y){
            const bool xBest=moveUci(x)==moveUci(best);
            const bool yBest=moveUci(y)==moveUci(best);
            if(xBest!=yBest)return xBest;
            int xv=pieceValue(p.board[x.to])*10-pieceValue(p.board[x.from]);
            int yv=pieceValue(p.board[y.to])*10-pieceValue(p.board[y.from]);
            return xv>yv;
        });
    }
    return best;
}
unsigned long long perft(const Position& p,int depth) { if(depth==0)return 1; unsigned long long nodes=0; for(const Move& m:legalMoves(p))nodes+=perft(makeMove(p,m),depth-1); return nodes; }
}
int main(int argc,char**argv) {
    if(argc==3&&std::string(argv[1])=="--perft") { Position p; if(!loadFen(p,START_FEN))return 2; int d=std::max(0,std::atoi(argv[2])); std::cout<<perft(p,d)<<'\n'; return 0; }
    Position pos; loadFen(pos,START_FEN); std::string line;
    while(std::getline(std::cin,line)) { std::istringstream in(line); std::string cmd; in>>cmd;
        if(cmd=="uci") { std::cout<<"id name PeriChess 0.3.0\nid author alasdeperiquito-sketch\noption name Hash type spin default 16 min 1 max 4096\nuciok"<<std::endl; }
        else if(cmd=="isready")std::cout<<"readyok"<<std::endl;
        else if(cmd=="ucinewgame")loadFen(pos,START_FEN);
        else if(cmd=="position") { std::string kind; in>>kind; Position candidate; bool ok=false; if(kind=="startpos") { ok=loadFen(candidate,START_FEN); } else if(kind=="fen") { std::string fen,part; for(int i=0;i<6&&in>>part;++i){if(i)fen+=' ';fen+=part;} ok=loadFen(candidate,fen); } if(ok) { std::string token; if(in>>token&&token=="moves")while(in>>token) { if(!applyUci(candidate,token)){ok=false;break;} } if(ok)pos=candidate; } }
        else if(cmd=="go") { int depth=4; std::string token; while(in>>token)if(token=="depth"&&in>>depth){} depth=std::clamp(depth,1,8); auto moves=legalMoves(pos); if(moves.empty())std::cout<<"bestmove 0000"<<std::endl; else { Move best=findBest(pos,depth); std::cout<<"bestmove "<<moveUci(best)<<std::endl; } }
        else if(cmd=="stop"){}
        else if(cmd=="quit")break;
    }
    return 0;
}
