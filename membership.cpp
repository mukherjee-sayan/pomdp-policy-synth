#include <regex>
#include <sstream>

#include <despot/solver/despot.h>
#include <despot/planner.h>

int main() {
    
    // reading the drn filename 
    std::string filename;
    std::getline(std::cin, filename);

    // reading the input (action, observation) pairs
    std::string word1, word2; // a word over (action, observation) pairs
    
    std::vector<int> action;
    std::vector<int> obs;
    std::getline(std::cin, word1);
    std::getline(std::cin, word2);

    std::istringstream w1(word1);
    std::istringstream w2(word2);

    int a, o;
    while(w1 >> a) action.push_back(a);
    while(w2 >> o) obs.push_back(o);

    // creating the model

    MyPlanner* myplanner = new MyPlanner(filename);
    auto model = myplanner->InitializeModel(NULL);
    
    std::string world_type; // when nothing is selected, it chooses "pomdp"
    despot::World* world = myplanner->InitializeWorld(world_type, model, NULL);

    despot::State* world_init_state = world->GetCurrentState();
    // create default scenario lower and upper bounds
    despot::ScenarioLowerBound* lb = model->CreateScenarioLowerBound(); 
    despot::ScenarioUpperBound* ub = model->CreateScenarioUpperBound();


    despot::DESPOT* solver = new despot::DESPOT(model, lb, ub, 
                                                model->InitialBelief(world_init_state));

    assert(action.size() == obs.size());
    if (action.size() >= 1) {
      for (int i = 0; i < action.size(); i++) 
          solver->BeliefUpdate(action[i], obs[i]);
    }
    
    std::cout << solver->Search().action << std::endl;

    return 1;
}