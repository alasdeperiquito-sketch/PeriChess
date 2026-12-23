#include <iostream>
#include <sstream>
#include <string>

namespace {
constexpr const char* kName = "PeriChess";
constexpr const char* kVersion = "0.1.0";
}

int main() {
    std::string line;
    while (std::getline(std::cin, line)) {
        std::istringstream input(line);
        std::string command;
        input >> command;

        if (command == "uci") {
            std::cout << "id name " << kName << " " << kVersion << '\n';
            std::cout << "id author alasdeperiquito-sketch\n";
            std::cout << "option name Hash type spin default 16 min 1 max 4096\n";
            std::cout << "uciok" << std::endl;
        } else if (command == "isready") {
            std::cout << "readyok" << std::endl;
        } else if (command == "go") {
            // Never fabricate a move before legal move generation is implemented.
            std::cout << "bestmove 0000" << std::endl;
        } else if (command == "quit") {
            break;
        } else if (command == "ucinewgame" || command == "stop" ||
                   command == "ponderhit" || command == "position" ||
                   command == "setoption") {
            // Protocol commands reserved for the upcoming board/search modules.
        }
    }
    return 0;
}
