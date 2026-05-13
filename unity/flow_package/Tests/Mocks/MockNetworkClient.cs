using System;
using System.Collections.Generic;
using NexusLite.Workflow.Runtime.Network;

namespace NexusLite.Workflow.Tests.Mocks
{
    public class MockNetworkClient : INetworkClient
    {
        private readonly HashSet<string> calledApis = new HashSet<string>();

        public bool WasCalled(string api)
        {
            return calledApis.Contains(api);
        }

        public void Send(string api, object payload, Action<object> onSuccess, Action<string> onError)
        {
            calledApis.Add(api);
            onSuccess?.Invoke(null);
        }
    }
}
