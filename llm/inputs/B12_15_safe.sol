// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract ModuleManager {
    address public authorizer;

    constructor(address authorizer_) payable {
        authorizer = authorizer_;
    }

    receive() external payable {}

    function execute(address module, bytes calldata data) external {
        (bool ok, ) = authorizer.staticcall(abi.encodeWithSignature("check(address)", msg.sender));
        require(ok);
        (bool done, ) = module.delegatecall(data);
        require(done);
    }
}
