#include <iostream>
#include <despot/planner.h>

#include "drn.h"

using namespace despot;

class MyPlanner: public Planner {
private:
    std::string drn_filename;
public:
  MyPlanner(std::string filename) : drn_filename(filename) {}

  DSPOMDP* InitializeModel(option::Option* options) {
    // std::cout << "drn_filename = " << MyPlanner::drn_filename << std::endl;
    DSPOMDP* model = new Drn(MyPlanner::drn_filename);
    return model;
  }

  World* InitializeWorld(std::string& world_type, DSPOMDP* model, option::Option* options)
  {
      return InitializePOMDPWorld(world_type, model, options);
  }

  void InitializeDefaultParameters() {
  }

  std::string ChooseSolver(){
	  return "DESPOT";
  }
};
