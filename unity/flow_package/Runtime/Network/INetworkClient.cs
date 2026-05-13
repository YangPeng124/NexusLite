using System;

namespace NexusLite.Workflow.Runtime.Network
{
    public interface INetworkClient
    {
        void Send(string api, object payload, Action<object> onSuccess, Action<string> onError);
    }
}
