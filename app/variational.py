"""Two-layer RY/CZ quantum neural network with a shared variational ansatz."""
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit


def ansatz_circuit(qc, theta):
    n = qc.num_qubits
    for q in range(n):
        qc.ry(theta[q],q)
    for q in range(n-1):
        qc.cz(q,q+1)
    for q in range(n):
        qc.ry(theta[n+q],q)
    return qc


class Variational:
    def __init__(self, qubits):
        self.n = qubits
        basis = np.arange(2**qubits)
        bits = (basis[:,None] >> np.arange(qubits)) & 1
        self.zero = [basis[bits[:,q]==0] for q in range(qubits)]
        self.one = [basis[bits[:,q]==1] for q in range(qubits)]
        self.phase = 1-2*(np.sum(bits[:,:-1]*bits[:,1:],axis=1)%2)
        self.observable = 1-2*bits

    def expectations(self, states, theta):
        vector = states.copy()
        for i,angle in enumerate(theta):
            q = i % self.n
            c,s = np.cos(angle/2), np.sin(angle/2)
            a,b = vector[:,self.zero[q]], vector[:,self.one[q]]
            vector[:,self.zero[q]] = c*a - s*b
            vector[:,self.one[q]] = s*a + c*b
            if i == self.n-1:
                vector *= self.phase
        return np.abs(vector)**2 @ self.observable

    def probabilities(self, states, parameters):
        theta, weights, bias = self.split(parameters)
        return expit(self.expectations(states,theta) @ weights + bias)

    def split(self, parameters):
        return parameters[:2*self.n], parameters[2*self.n:-4].reshape(self.n,4), parameters[-4:]

    def train(self, states, labels, seed):
        rng = np.random.default_rng(seed)
        initial = rng.normal(0,.25,6*self.n+4)
        initial[-4:] = np.log(labels.mean(axis=0)/(1-labels.mean(axis=0)))
        shift = np.eye(2*self.n) * np.pi/2
        scale = labels.size

        def objective(parameters):
            theta, weights, bias = self.split(parameters)
            expectations = self.expectations(states,theta)
            logits = expectations @ weights + bias
            nll = np.mean(np.logaddexp(0, logits)-labels*logits)
            error = (expit(logits)-labels)/scale
            backprop = error @ weights.T
            quantum_gradient = [
                np.sum(backprop*(self.expectations(states,theta+direction)
                                 -self.expectations(states,theta-direction)))/2
                for direction in shift
            ]
            reg = .015
            value = nll + reg*np.sum(weights**2)/2
            gradient = np.concatenate([quantum_gradient,(expectations.T @ error+reg*weights).ravel(),
                                       error.sum(axis=0)])
            return value,gradient

        return minimize(objective,initial,method="L-BFGS-B",jac=True,options={"maxiter":35,"ftol":1e-8})
