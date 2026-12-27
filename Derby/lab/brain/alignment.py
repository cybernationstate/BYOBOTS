"""From Plato’s Imprint scripts/run_h60.py. Source ported to CPU. See third_party/PLATO-LICENSE."""
import torch

class WhitenedProcrustesMap:
    def __init__(self, X, Y, rank=None, alpha=0.0, gamma_frac=0.05, shuffle=False, seed=42):
        X = X.cpu().float()
        Y = Y.cpu().float()
        self.mu_A = X.mean(0)
        self.mu_B = Y.mean(0)
        Xc = X - self.mu_A
        Yc = Y - self.mu_B
        if shuffle:
            g = torch.Generator(device='cpu').manual_seed(seed)
            Yc = Yc[torch.randperm(len(Yc), generator=g, device='cpu')]

        max_r = min(Xc.shape[0] - 1, Xc.shape[1], Yc.shape[1])
        r = max_r if (rank is None or rank >= max_r) else rank
        _, sA, VtA = torch.linalg.svd(Xc, full_matrices=False)
        _, sB, VtB = torch.linalg.svd(Yc, full_matrices=False)
        VA = VtA[:r].T.contiguous()
        VB = VtB[:r].T.contiguous()
        sA_r = sA[:r]
        sB_r = sB[:r]

        if alpha == 0.0:
            A = Xc @ VA
            B = Yc @ VB
            U, _, Vt = torch.linalg.svd(A.T @ B, full_matrices=False)
            R = U @ Vt
            scale = float((B.norm() / (A.norm() + 1e-8)).item())
            self.M = (scale * (VA @ R)) @ VB.T
            self.whitened_err = float(((B - scale * (A @ R)).norm() / (B.norm() + 1e-8)).item())
        else:
            gA = gamma_frac * (sA_r.pow(2).mean())
            gB = gamma_frac * (sB_r.pow(2).mean())
            wA = (sA_r.pow(2) + gA).pow(-alpha / 2.0)
            wB_inv = (sB_r.pow(2) + gB).pow(-alpha / 2.0)
            wB_fwd = (sB_r.pow(2) + gB).pow(+alpha / 2.0)
            Aw = (Xc @ VA) * wA
            Bw = (Yc @ VB) * wB_inv
            U, _, Vt = torch.linalg.svd(Aw.T @ Bw, full_matrices=False)
            R = U @ Vt
            M_raw = ((VA * wA) @ R) @ (VB * wB_fwd).T
            pred_tr = Xc @ M_raw
            scale = float((Yc.norm() / (pred_tr.norm() + 1e-8)).item())
            self.M = scale * M_raw
            self.whitened_err = float(((Bw - Aw @ R).norm() / (Bw.norm() + 1e-8)).item())

    def map_full(self, H_A):
        return (self.mu_B + (H_A.cpu().float() - self.mu_A) @ self.M).cpu()



