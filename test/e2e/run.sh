#!/usr/bin/env bash
# Runs the cases on a fresh Linux machine: kind, oasgen-provider, this chart, the simulated ServiceNow. Results in /tmp/results.
set -uo pipefail
cd "$(dirname "$0")/../.."; R=/tmp/results; mkdir -p "$R" /tmp/b; export PATH=/tmp/b:$PATH NS=sn-e2e
OAS=1.21.0 OCI=oci://ghcr.io/krateo-platformops/charts
fail() { echo "SETUP FAILED: $*" | tee -a "$R/summary.txt"; kubectl get pods,restdefinitions -A >"$R/state.txt" 2>&1; kubectl get restdefinition -A -o yaml >>"$R/state.txt" 2>&1; exit 1; }
curl -fsSL https://get.docker.com | sudo sh >/dev/null 2>&1; sudo chmod 666 /var/run/docker.sock
curl -fsSLo /tmp/b/kind https://github.com/kubernetes-sigs/kind/releases/download/v0.33.0/kind-linux-amd64
curl -fsSLo /tmp/b/kubectl https://dl.k8s.io/release/v1.37.0/bin/linux/amd64/kubectl
curl -fsSL https://get.helm.sh/helm-v3.20.2-linux-amd64.tar.gz | tar xz -C /tmp/b --strip-components=1 linux-amd64/helm; chmod +x /tmp/b/*
kind create cluster --image kindest/node:v1.37.0@sha256:a1ed56cfb0e7b93589bdf97c8cd566405a265939e3620fc4f5de89adff580ae5 >"$R/kind.log" 2>&1 || fail cluster
helm install oasgen-crds $OCI/oasgen-provider-crds --version $OAS -n krateo-system --create-namespace --wait --timeout 3m >"$R/helm.log" 2>&1 || fail "oasgen definitions"
helm install oasgen $OCI/oasgen-provider --version $OAS -n krateo-system --set-string rdc.env.REST_CONTROLLER_RESYNC_INTERVAL=30s --wait --timeout 5m >>"$R/helm.log" 2>&1 || fail oasgen-provider
kubectl create ns $NS; kubectl -n $NS create configmap fake-servicenow --from-file=test/e2e/fake_servicenow.py; kubectl -n $NS apply -f test/e2e/fake.yaml
kubectl -n $NS create secret generic made-up-login --from-literal=username=e2e --from-literal=password=made-up
kubectl -n $NS rollout status deploy/fake-servicenow --timeout=180s || fail "simulated ServiceNow"
sed -i "s/CHART_VERSION/0.0.0/g" chart/Chart.yaml
helm install sn chart -n krateo-system --set servicenow.baseUrl=http://fake-servicenow.$NS.svc.cluster.local:8080 >>"$R/helm.log" 2>&1 || fail chart
for _ in $(seq 60); do kubectl get crd changerequests.servicenow.ogen.krateo.io changerequestconfigurations.servicenow.ogen.krateo.io >/dev/null 2>&1 && break; sleep 4; done
kubectl get crd changerequests.servicenow.ogen.krateo.io changerequestconfigurations.servicenow.ogen.krateo.io -o yaml >"$R/crds.yaml" 2>&1 || fail "the kind was not generated"
kubectl get restdefinition -A -o yaml >"$R/restdefinition.yaml"; kubectl wait restdefinition --all -A --for=condition=Ready --timeout=240s || fail "the definition is not Ready"
kubectl -n $NS apply -f - <<Y || fail configuration
apiVersion: servicenow.ogen.krateo.io/v1alpha1
kind: ChangeRequestConfiguration
metadata: {name: e2e, namespace: $NS}
spec: {authentication: {basic: {usernameRef: {name: made-up-login, namespace: $NS, key: username}, passwordRef: {name: made-up-login, namespace: $NS, key: password}}}}
Y
kubectl -n $NS port-forward svc/fake-servicenow 8080:8080 >/dev/null 2>&1 & sleep 4
python3 -I test/e2e/cases.py http://127.0.0.1:8080 $NS 2>&1 | tee -a "$R/summary.txt"; rc=${PIPESTATUS[0]}
curl -s http://127.0.0.1:8080/_admin/state >"$R/calls.json"; kubectl get changerequests.servicenow.ogen.krateo.io -A -o yaml >"$R/resources.yaml"; kubectl get events -A >"$R/events.txt"
kubectl get restdefinition -A -o yaml >"$R/restdefinition.yaml"
for d in $(kubectl get deploy -A -o name | grep -i changerequest); do kubectl -n krateo-system logs "$d" --tail=3000 >"$R/operator.log" 2>&1; done
exit "$rc"
