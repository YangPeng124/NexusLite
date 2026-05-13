using UnityEngine;

namespace NexusLite.Workflow.Runtime.Module
{
    public abstract class ModuleEntryBase : MonoBehaviour
    {
        public string ModuleId;

        public virtual void Initialize()
        {
        }

        public virtual void Shutdown()
        {
        }
    }
}
