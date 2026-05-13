using System;
using System.Collections.Generic;
using UnityEngine;

namespace NexusLite.Workflow.Runtime.UI
{
    public class VirtualList : MonoBehaviour
    {
        [SerializeField] private RectTransform contentRoot;
        [SerializeField] private GameObject itemPrefab;
        [SerializeField] private int bufferCount = 6;

        private readonly List<GameObject> pooledItems = new List<GameObject>();
        private int dataCount;
        private Action<int, GameObject> bindItem;

        public int DataCount => dataCount;
        public int ActiveItemCount => pooledItems.Count;

        public void SetData(int count, Action<int, GameObject> binder)
        {
            dataCount = Mathf.Max(0, count);
            bindItem = binder;
            EnsurePool(Mathf.Min(dataCount, bufferCount));
            RebindFrom(0);
        }

        public void RebindFrom(int startIndex)
        {
            if (bindItem == null)
            {
                return;
            }

            for (var i = 0; i < pooledItems.Count; i++)
            {
                var dataIndex = startIndex + i;
                var item = pooledItems[i];
                item.SetActive(dataIndex < dataCount);
                if (dataIndex < dataCount)
                {
                    bindItem.Invoke(dataIndex, item);
                }
            }
        }

        private void EnsurePool(int count)
        {
            if (contentRoot == null || itemPrefab == null)
            {
                return;
            }

            while (pooledItems.Count < count)
            {
                pooledItems.Add(Instantiate(itemPrefab, contentRoot));
            }
        }
    }
}
