# Tutorial problem classes

<!-- cspell:ignore DMRG Floquet Heeger Kondo QOBLIB Undriven Unfrustrated autoregressive kagome multiclass polaron undoped -->

This page defines the Hamiltonian simulation and quantum machine learning problem classes for Applied tutorials, as listed on [Contribute a tutorial](https://quantum.cloud.ibm.com/docs/tutorials/contribute). Optimization problem classes come from the [Quantum Optimization Benchmarking Library (QOBLIB)](https://arxiv.org/abs/2504.03832). Reviewers use these definitions to check whether a proposal fits a class, as described in the [guide to adding tutorials](adding-tutorials.md).

Applied problem classes are problems where the best classical methods already struggle at the sizes current hardware can reach. Each one names its target quantity, the classical reference to compare against, and what counts as a real instance.

Values marked _to be defined_ are still being set.

## Hamiltonian simulation

### Electron-phonon dynamics

- **Systems:** Lattice models of electrons coupled to lattice vibrations, such as the Holstein, Su-Schrieffer-Heeger (SSH), and Holstein-Hubbard models.
- **Target quantity:** Electron density and phonon occupation over time after a quench, such as polaron formation.
- **Classical reference:** Tensor network time evolution with a truncated phonon basis.
- **Real instance:** Lattice size, phonon truncation, and evolution time beyond converged classical simulation: _to be defined_.
- **Out of scope:** Static polaron ground states.

### Lattice gauge real-time dynamics

- **Systems:** Lattice gauge theories, such as Z<sub>2</sub>, U(1), and SU(2) theories in one or two spatial dimensions.
- **Target quantity:** Real-time observables, such as string breaking and hadron dynamics.
- **Classical reference:** Tensor network time evolution.
- **Real instance:** _To be defined._
- **Out of scope:** Static spectra and ground states.

### Chaotic Hamiltonian

- **Systems:** Chaotic many-body Hamiltonians, such as the SYK model and chaotic spin models.
- **Target quantity:** Out-of-time-order correlators and the spectral form factor.
- **Classical reference:** Exact diagonalization at small sizes, and tensor network or Pauli propagation methods at larger sizes.
- **Real instance:** _To be defined._
- **Out of scope:** Integrable models.

### Frustrated magnets

- **Systems:** Spin models with competing interactions, such as triangular, kagome, and J<sub>1</sub>-J<sub>2</sub> lattices.
- **Target quantity:** Ground-state and finite-temperature observables, such as correlation functions and order parameters.
- **Classical reference:** DMRG, tensor network methods, and quantum Monte Carlo where the sign problem allows.
- **Real instance:** _To be defined._
- **Out of scope:** Unfrustrated one-dimensional chains, which belong to the spin chains class.

### Kicked and Floquet spin dynamics

- **Systems:** Periodically driven spin models, such as kicked Ising models on two-dimensional or heavy-hex lattices.
- **Target quantity:** Observables, such as magnetization and correlators, over many drive periods.
- **Classical reference:** Tensor network, Pauli propagation, and belief propagation methods.
- **Real instance:** _To be defined._
- **Out of scope:** Undriven one-dimensional chains, which belong to the spin chains class.

### Symmetric spin dynamics

- **Systems:** Spin models with symmetries, such as Heisenberg chains that model real materials like KCuF<sub>3</sub>.
- **Target quantity:** The dynamical structure factor, as measured in neutron scattering.
- **Classical reference:** Tensor network time evolution.
- **Real instance:** _To be defined._
- **Out of scope:** Ground-state energies.

### Doped 2D Fermi-Hubbard dynamics

- **Systems:** The two-dimensional Fermi-Hubbard model away from half filling.
- **Target quantity:** Charge and spin dynamics after a quench.
- **Classical reference:** Tensor network time evolution.
- **Real instance:** _To be defined._
- **Out of scope:** Ground states and the undoped model.

### Quantum impurity models

- **Systems:** Impurity models, such as the Anderson and Kondo models, including impurity solvers within embedding methods.
- **Target quantity:** The impurity Green's function.
- **Classical reference:** Exact diagonalization with a small bath, DMRG, and quantum Monte Carlo.
- **Real instance:** _To be defined._
- **Out of scope:** Impurity ground-state energy on its own, which only partly covers this class.

## Quantum machine learning

Applied classes are problems where the best classical methods already struggle at the sizes current hardware can reach, as in the other domains. For learning from quantum data, that means the data must come from states or dynamics that are too large to simulate classically.

### Quantum property prediction

- **Data:** Measurements of quantum states prepared by circuits that are too large to simulate classically.
- **Target quantity:** The number of samples needed to predict a property to a target error.
- **Classical reference:** Learning from classical shadows with the same measurement budget.
- **Real instance:** _To be defined._
- **Out of scope:** States that classical methods can simulate at the same size, and properties that are computed directly rather than learned.

### Hamiltonian learning

- **Data:** Measurements of the states or dynamics of a Hamiltonian with unknown parameters, at sizes or evolution times that are too large to simulate classically.
- **Target quantity:** Parameter error versus the number of samples.
- **Classical reference:** Classical estimation from the same measurement budget.
- **Real instance:** _To be defined._
- **Out of scope:** Hamiltonians whose parameters are already known, and dynamics that classical methods can simulate at the same size.

### Generative learning of hard distributions

- **Data:** Samples from distributions that are hard to sample classically at the tutorial's size.
- **Target quantity:** Sampling fidelity or cross-entropy.
- **Classical reference:** Classical generative models, such as autoregressive networks.
- **Real instance:** _To be defined._
- **Out of scope:** Distributions that are easy to sample classically.
