# `cplus` -- Synthesizing POMDP Policies: Sampling Meets Model-checking via Learning

This repository implements the policy synthesis framework `cplus` proposed in the following paper for Partially Observable Markov Decision Processes (POMDP).

> **Synthesizing POMDP Policies: Sampling Meets Model-checking via Learning** \
> Debraj Chakraborty, Anirban Majumdar, Prince Mathew, Sayan Mukherjee, and Jean-François Raskin\
> to appear, in the proceedings of [CAV 2026](https://conferences.i-cav.org/2026/)


> In this branch we provide the scripts (inside the `scripts/` folder) to regenerate the results reported in the paper. Once all the dependencies (mentioned below) are installed,
`run-smoke.sh` will run a very small set of benchmarks, `run-repr.sh` a larger set, and `run-all.sh` will run the full set of benchmarks reported in the paper. The scripts *need* to be run from the outermost folder (where this README file resides) using the command `./scripts/<filename>`, for example `./scripts/run-smoke.sh`.

This framework incorporates automata learning and model checking to synthesize formally verified policies for POMDPs. 
We build upon the automata learning algorithm L*. 
Some parts of our implementation have been inspired from the implementation of L* algorithm in [AALpy](https://github.com/DES-Lab/AALpy). 

The framework uses two oracles: (i) action oracle, and (ii) model-checking oracle. 
For the action oracle, we currently provide support for using two tools: (a) [Despot](https://github.com/AdaCompNUS/despot), and (b) [Storm](https://www.stormchecker.org/).
For model-checking we currently only support [Storm](https://www.stormchecker.org/).

## How to run `cplus`

First, one needs to download the source code of `cplus`. This can be done by cloning this repository:
```bash
git clone https://github.com/mukherjee-sayan/pomdp-policy-synth.git
```

Then, the dependencies of our tool need to be installed.

### Dependencies

- [Despot](https://github.com/debrajrc/despot): we use a slightly modified version of [Despot](https://github.com/AdaCompNUS/despot),
- [Storm](https://gitlab.com/debrajrc/storm-pomdp-mealy-machines): we also use a modified version of [Storm](https://www.stormchecker.org/),
- [AALpy](https://github.com/DES-Lab/AALpy): we make use of several functions defined in AALpy,
- The other Python packages that we use are mentioned in the [requirements.txt](requirements.txt) file.

The detailed instructions for installing the individual tools can be found in their respective repositories.

Once these are installed, depending on the installation locations, one may need to update the paths stored in `DESPOT_DIR` and `STORM_DIR` in the [config.py](./config.py) file. 
With this, we are all set to run `cplus` on example POMDPs. But before that, let us briefly tell you the input format that `cplus` expects.

### Input file format for `cplus`

`cplus` expects the POMDPs to be in [DiRect eNcoding format (`DRN`)](https://www.stormchecker.org/documentation/background/drn.html) supported by Storm. 
A POMDP can be described in [`Prism`](https://www.prismmodelchecker.org/manual/ThePRISMLanguage/PartiallyObservableModels) format and then converted to `DRN` using Storm:
```bash
storm-pomdp --prism <filename.prism> --prop <filename.props> --exportbuild <filename.drn> --buildfull
```

The target property that `cplus` is aiming to synthesize a policy for, also needs to be specified using [Prism format](https://www.prismmodelchecker.org/manual/PropertySpecification/Introduction). 
We currently only support a subset of the logic PCTL, that can be model-checked using Storm and for which we can get a **finite** counterexample.
```text
Safety: Pmin=?[F"bad"];
Reachability: Pmax=?[F "goal"];
Reach-avoid: Pmax=?[!"bad" U "goal"];
```
For reachability and reach-avoid objectives, you must provide an additional argument indicating the maximum counterexample size.

The specification needs to be specified inside a `.props` file.

**NOTE:** These two files (`.drn` and `.props`) must have the same file name, which should match with the name of the folder they are in. That is, one needs to have the following folder structure:
```
example/
├── example.drn           # drn file describing the POMDP
└── example.props         # The specification for policy synthesis
```

### Running `cplus` on example input

To run `cplus` on an example POMDP, one needs to execute the following command:

```bash
  python3 learn.py --inp <filename> --t <threshold> --path-max-length <length> 
```
By default, Despot is used as the action oracle. To use Storm as the action oracle, one needs to additionally pass the argument `--storm-strat y`. 

**NOTE:** The `<filename>` to be provided must contain the full path to the `.drn` file, but the extension `.drn` must be omitted. An example is given below, where the folder `./inputs/Remaining/Hallway/hallway/` contains the file `hallway.drn` and also `hallway.props`.

### Example ###
```bash
python3 learn.py --inp ./inputs/Remaining/Hallway/hallway/hallway --t 0.5 --path-max-length 500
```
This will use Despot as the action oracle.
The synthesized policy will be written to `tmp/hypothesis.dot`. 

### Building from Docker

We also provide a [Dockerfile](./Dockerfile) to build our tool in Docker. To build the docker image, one can follow the following steps: 

- Install Docker as described at https://docs.docker.com/get-docker/.

- Download the source code of `cplus` by cloning this repository.
  ```
  git clone https://github.com/mukherjee-sayan/pomdp-policy-synth.git
  ```

- From the base directory, where a `Dockerfile` resides, run the following command to build a docker image `cplus`.

  ```
  docker build -t cplus .
  ```
  **Note**: When building the docker image, docker clones the git repositories of [Despot](https://github.com/debrajrc/despot) and [Storm](https://gitlab.com/debrajrc/storm-pomdp-mealy-machines) and also installs all the dependencies.

- Once the image is built, it can be run using the following command:
  ```
    docker run -it cplus 
  ```

- This will start a prompt inside the docker, where the user can use cplus, by running 
  ```
  python3 learn.py --inp ./inputs/Remaining/Hallway/hallway/hallway --t 0.5 --path-max-length 500
  ```


## Contributors 

The list of people who have contributed to this codebase are given below, in the alphabetical order of their last names.
- [Debraj Chakraborty](https://debrajrc.github.io/)
- [Anirban Majumdar](https://anirban11.github.io/)
- [Prince Mathew](https://princemathew07.github.io/)
- [Sayan Mukherjee](https://mukherjee-sayan.github.io/)