#include "CoreMinimal.h"
namespace EComponentMobility {enum Type {Static};}
namespace ECollisionEnabled {enum Type {NoCollision};}
class UHierarchicalInstancedStaticMeshComponent:public USceneComponent {public: void SetMobility(int) {} void SetCollisionEnabled(int) {} void SetGenerateOverlapEvents(bool) {} void SetCastShadow(bool) {}};
